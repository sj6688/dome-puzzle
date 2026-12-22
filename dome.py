import sys
import random
import os
import tkinter as tk
from tkinter import filedialog

import cv2
import numpy as np
import pygame

pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Dome Example")


color_white = (255, 255, 255)
color_black = (0, 0, 0)
color_red = (255, 0, 0)
color_green = (0, 255, 0)
color_blue = (0, 0, 255)
color_yellow = (255, 215, 0)
color_orange = (255, 140, 0)
color_purple = (150, 60, 200)
color_cyan = (0, 190, 210)
color_pink = (235, 95, 165)
color_grid = (205, 205, 205)


# 九宫格：3 行 3 列，每格 50 像素，左上角在 (100, 100)
GRID = 3
CELL = 50
grid_x = 100
grid_y = 100
board_width = GRID * CELL
board_height = GRID * CELL
import_button_rect = pygame.Rect(100, 40, 120, 36)
reset_button_rect = pygame.Rect(240, 40, 140, 36)
cjk_font_candidates = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
)
cjk_font_path = next(
    (path for path in cjk_font_candidates if os.path.isfile(path)),
    None,
)
status_font = (
    pygame.font.Font(cjk_font_path, 18)
    if cjk_font_path is not None
    else pygame.font.Font(None, 18)
)
status_message = ""


# 色块：位置用格子下标 [列, 行] 记，取值 0 ~ GRID-1
# 8 块占满 9 格，只留 (2, 2) 这一个空位
blocks = [
    [0, 0, color_red],
    [1, 0, color_yellow],
    [2, 0, color_orange],
    [0, 1, color_blue],
    [1, 1, color_green],
    [2, 1, color_purple],
    [0, 2, color_cyan],
    [1, 2, color_pink],
]
tile_surfaces = []
block_tile_indices = []
board = []
missing_idx = None
missing_surface = None
game_over = False
game_started = False


def prepare_image_for_board(image):
    """Center-crop the image to the board aspect ratio, then resize it."""
    image_height, image_width = image.shape[:2]

    if image_width * board_height > image_height * board_width:
        crop_width = image_height * board_width // board_height
        left = (image_width - crop_width) // 2
        image = image[:, left:left + crop_width]
    else:
        crop_height = image_width * board_height // board_width
        top = (image_height - crop_height) // 2
        image = image[top:top + crop_height, :]

    interpolation = (
        cv2.INTER_AREA
        if image.shape[1] > board_width or image.shape[0] > board_height
        else cv2.INTER_LINEAR
    )
    return cv2.resize(image, (board_width, board_height), interpolation=interpolation)


def split_image_into_tiles(image):
    """Split an image into row-major pygame surfaces, including edge pixels."""
    image_height, image_width = image.shape[:2]
    if image_width < GRID or image_height < GRID:
        raise ValueError("图片尺寸太小，宽和高都必须至少为 3 像素。")

    tiles = []
    for row in range(GRID):
        top = row * image_height // GRID
        bottom = (row + 1) * image_height // GRID
        for col in range(GRID):
            left = col * image_width // GRID
            right = (col + 1) * image_width // GRID
            tile = image[top:bottom, left:right]
            if tile.size == 0:
                raise ValueError("图片切分失败，图块为空。")

            rgb_tile = cv2.cvtColor(tile, cv2.COLOR_BGR2RGB)
            # frombuffer reads row-major RGB bytes; copy detaches the Surface
            # from the temporary NumPy buffer without surfarray axis swapping.
            surface = pygame.image.frombuffer(
                np.ascontiguousarray(rgb_tile).tobytes(),
                (right - left, bottom - top),
                "RGB",
            ).copy()
            tiles.append(surface)
    return tiles


def load_image_tiles(image_path):
    """Read an image through NumPy so paths containing Chinese characters work."""
    encoded_image = np.fromfile(image_path, dtype=np.uint8)
    image = cv2.imdecode(encoded_image, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("无法读取图片，请选择有效的图片文件。")
    if image.shape[1] < GRID or image.shape[0] < GRID:
        raise ValueError("图片尺寸太小，宽和高都必须至少为 3 像素。")
    image = prepare_image_for_board(image)
    return split_image_into_tiles(image)


def import_image():
    """Choose an image and replace the block colors only after a full load."""
    global tile_surfaces, status_message

    try:
        root = tk.Tk()
        root.withdraw()
        try:
            image_path = filedialog.askopenfilename(
                title="选择拼图图片",
                filetypes=[
                    ("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff"),
                    ("所有文件", "*.*"),
                ],
            )
        finally:
            root.destroy()
    except tk.TclError:
        status_message = "无法打开图片选择窗口。"
        return

    if not image_path:
        return

    try:
        tiles = load_image_tiles(image_path)
    except OSError:
        status_message = "图片读取失败，请检查文件是否可访问。"
        return
    except (ValueError, cv2.error, pygame.error):
        status_message = "图片无效或无法切分，请选择尺寸足够的图片。"
        return

    if len(tiles) != GRID * GRID:
        status_message = "图片切分失败，请重新选择图片。"
        return

    if start_new_game(tiles):
        status_message = "图片导入成功，新拼图已开始。"


def move_all(dx, dy):
    """所有色块一起往 (dx, dy) 走一格；dx / dy 是格子数（±1）。

    每块单独判断：走完还在九宫格里吗？目标格被别的色块占着吗？
    两个都没问题才移动，否则原地不动。
    """
    # 按键前的占位快照，判断一律用它，
    # 这样色块之间互不影响，也不会因为检查顺序不同而出不同结果
    taken = {(col, row) for col, row, _ in blocks}

    for block in blocks:
        col, row = block[0], block[1]
        tc, tr = col + dx, row + dy

        inside = 0 <= tc < GRID and 0 <= tr < GRID
        if inside and (tc, tr) not in taken:
            block[0], block[1] = tc, tr


def valid_neighbors(cell_index):
    """Return board indices that share an edge with the given cell."""
    row, col = divmod(cell_index, GRID)
    neighbors = []
    if row > 0:
        neighbors.append(cell_index - GRID)
    if row < GRID - 1:
        neighbors.append(cell_index + GRID)
    if col > 0:
        neighbors.append(cell_index - 1)
    if col < GRID - 1:
        neighbors.append(cell_index + 1)
    return neighbors


def is_solved_board():
    """Check the goal state before the missing surface is restored."""
    return (
        len(board) == GRID * GRID
        and missing_idx is not None
        and board[missing_idx] is None
        and all(board[index] == index for index in range(GRID * GRID)
                if index != missing_idx)
    )


def sync_blocks_from_board():
    """Adapt board[9] positions to the existing [col, row, surface] blocks."""
    if len(board) != GRID * GRID or len(blocks) != GRID * GRID - 1:
        return False

    positions = {}
    empty_cells = []
    for cell_index, tile_index in enumerate(board):
        if tile_index is None:
            empty_cells.append(cell_index)
        else:
            if tile_index in positions or not 0 <= tile_index < GRID * GRID:
                return False
            positions[tile_index] = cell_index

    expected_tiles = set(range(GRID * GRID)) - {missing_idx}
    if len(empty_cells) != 1 or set(positions) != expected_tiles:
        return False
    if len(block_tile_indices) != GRID * GRID - 1:
        return False

    for block, tile_index in zip(blocks, block_tile_indices):
        cell_index = positions.get(tile_index)
        if cell_index is None or tile_index >= len(tile_surfaces):
            return False
        block[0] = cell_index % GRID
        block[1] = cell_index // GRID
        block[2] = tile_surfaces[tile_index]
    return True


def sync_board_from_blocks():
    """Rebuild board[9] after the existing movement function updates blocks."""
    global board

    if len(blocks) != GRID * GRID - 1 or len(block_tile_indices) != len(blocks):
        return False

    updated_board = [None] * (GRID * GRID)
    for block, tile_index in zip(blocks, block_tile_indices):
        col, row = block[0], block[1]
        if not (0 <= col < GRID and 0 <= row < GRID):
            return False
        if not 0 <= tile_index < GRID * GRID or tile_index == missing_idx:
            return False

        cell_index = row * GRID + col
        if updated_board[cell_index] is not None:
            return False
        updated_board[cell_index] = tile_index

    expected_tiles = set(range(GRID * GRID)) - {missing_idx}
    if updated_board.count(None) != 1:
        return False
    if {tile for tile in updated_board if tile is not None} != expected_tiles:
        return False

    board = updated_board
    return True


def shuffle_board():
    """Shuffle only with legal blank swaps, so every generated board is solvable."""
    global board

    if len(board) != GRID * GRID or missing_idx is None:
        return False

    blank = missing_idx
    previous_blank = None
    for _ in range(random.randint(100, 300)):
        options = [
            cell for cell in valid_neighbors(blank)
            if cell != previous_blank
        ]
        if not options:
            options = valid_neighbors(blank)
        next_cell = random.choice(options)
        board[blank], board[next_cell] = board[next_cell], None
        previous_blank, blank = blank, next_cell

    # Continue with another legal walk if the random walk returned to the goal.
    while is_solved_board():
        next_cell = random.choice(valid_neighbors(blank))
        board[blank], board[next_cell] = board[next_cell], None
        previous_blank, blank = blank, next_cell

    return True


def start_new_game(new_tiles=None):
    """Choose a missing tile, reset the board, then create a solvable shuffle."""
    global tile_surfaces, block_tile_indices, board
    global missing_idx, missing_surface, game_over, game_started, status_message

    if new_tiles is not None:
        if len(new_tiles) != GRID * GRID:
            status_message = "图块数量不足，无法开始游戏。"
            return False
        if any(not isinstance(tile, pygame.Surface) for tile in new_tiles):
            status_message = "图块数据无效，无法开始游戏。"
            return False
        tile_surfaces = list(new_tiles)

    if len(tile_surfaces) != GRID * GRID or any(
        not isinstance(tile, pygame.Surface) for tile in tile_surfaces
    ):
        status_message = "请先导入有效图片。"
        return False

    game_over = False
    game_started = False
    missing_idx = random.randrange(GRID * GRID)
    missing_surface = tile_surfaces[missing_idx]
    block_tile_indices = [
        index for index in range(GRID * GRID) if index != missing_idx
    ]
    blocks.clear()
    for tile_index in block_tile_indices:
        blocks.append([
            tile_index % GRID,
            tile_index // GRID,
            tile_surfaces[tile_index],
        ])

    board = list(range(GRID * GRID))
    board[missing_idx] = None
    if not shuffle_board() or not sync_blocks_from_board():
        status_message = "棋盘状态异常，无法开始游戏。"
        blocks.clear()
        block_tile_indices.clear()
        board = []
        missing_idx = None
        missing_surface = None
        return False

    game_started = True
    status_message = "新游戏开始，完成拼图即可揭晓缺失块。"
    return True


def check_win_and_finish():
    """Detect the goal, restore the missing surface once, and stop the game."""
    global board, game_over, status_message

    if game_over or not game_started or not is_solved_board():
        return False
    if missing_surface is None:
        status_message = "缺失图块数据为空，无法完成拼图。"
        return False
    if len(blocks) != GRID * GRID - 1 or len(block_tile_indices) != len(blocks):
        status_message = "图块数量异常，无法完成拼图。"
        return False

    # Restore the hidden Surface into the original missing cell.
    col = missing_idx % GRID
    row = missing_idx // GRID
    blocks.append([col, row, missing_surface])
    block_tile_indices.append(missing_idx)
    board[missing_idx] = missing_idx
    game_over = True
    status_message = "完成！游戏结束。"
    return True


def move_and_check(dx, dy):
    """Keep the original move_all API and synchronize its result to board[9]."""
    global status_message, game_over

    if not game_started or game_over:
        return
    move_all(dx, dy)
    if not sync_board_from_blocks():
        game_over = True
        status_message = "棋盘状态异常，已停止移动。"
        return
    check_win_and_finish()


def make_color_surface(color):
    surface = pygame.Surface((CELL, CELL))
    surface.fill(color)
    return surface


# The initial color demo also starts as a nine-tile puzzle before an image is imported.
default_tile_colors = [
    color_red,
    color_yellow,
    color_orange,
    color_blue,
    color_green,
    color_purple,
    color_cyan,
    color_pink,
    color_black,
]
tile_surfaces = [make_color_surface(color) for color in default_tile_colors]
start_new_game()

clock = pygame.time.Clock()

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if import_button_rect.collidepoint(event.pos):
                import_image()
            elif reset_button_rect.collidepoint(event.pos):
                start_new_game()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_i:
                import_image()
            elif event.key == pygame.K_r:
                start_new_game()
            elif event.key == pygame.K_LEFT:
                move_and_check(-1, 0)
            elif event.key == pygame.K_RIGHT:
                move_and_check(1, 0)
            elif event.key == pygame.K_UP:
                move_and_check(0, -1)
            elif event.key == pygame.K_DOWN:
                move_and_check(0, 1)


    screen.fill(color_white)

    pygame.draw.rect(screen, color_blue, import_button_rect, border_radius=4)
    button_text = status_font.render("导入图片 (I)", True, color_white)
    screen.blit(button_text, button_text.get_rect(center=import_button_rect.center))
    pygame.draw.rect(screen, color_green, reset_button_rect, border_radius=4)
    reset_text = status_font.render("开始 / 重置 (R)", True, color_white)
    screen.blit(reset_text, reset_text.get_rect(center=reset_button_rect.center))
    if status_message:
        message_text = status_font.render(status_message, True, color_black)
        screen.blit(message_text, (grid_x, grid_y + board_height + 12))

    # 画 3x3 九宫格的格子线
    for i in range(GRID + 1):
        gx = grid_x + i * CELL
        gy = grid_y + i * CELL
        pygame.draw.line(screen, color_grid, (gx, grid_y), (gx, grid_y + GRID * CELL))
        pygame.draw.line(screen, color_grid, (grid_x, gy), (grid_x + GRID * CELL, gy))
    # 外框加粗一点，看得出活动范围
    pygame.draw.rect(screen, color_black,
                     (grid_x, grid_y, GRID * CELL, GRID * CELL), 2)

    # 画色块：格子下标 -> 像素坐标，留 2 像素缝隙让格子线露出来
    for col, row, color in blocks:
        block_rect = pygame.Rect(
            grid_x + col * CELL + 2,
            grid_y + row * CELL + 2,
            CELL - 4,
            CELL - 4,
        )
        if isinstance(color, pygame.Surface):
            screen.blit(pygame.transform.smoothscale(color, block_rect.size), block_rect)
        else:
            pygame.draw.rect(screen, color, block_rect)

    pygame.display.flip()
    clock.tick(60)
