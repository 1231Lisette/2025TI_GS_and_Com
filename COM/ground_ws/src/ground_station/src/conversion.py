#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conversion.py

功能：
- 将无人机坐标 (x, y) → 格子编码（如 'A1' ~ 'I7'）
- 将格子编码 → 串口屏幕像素中心点坐标
- 可用于划线轨迹绘制、文字控件定位等
"""

from typing import Tuple

# ========== 配置区域（按你串口屏坐标图标定） ==========

# 每格的像素宽度、高度（由 A1→A9 与 B1→B7 推算得出）
CELL_W = 48
CELL_H = 48

# 左下角格子 A1B1 的中心点坐标（你提供的是 (113, 367)）
A1_X = 113
B1_Y = 367

# 总列数（A1 ~ A9）
GRID_COLS = 9
# 总行数（B1 ~ B7）
GRID_ROWS = 7

# ========== 坐标转换函数 ==========

def uav_to_grid_index(x: int, y: int) -> Tuple[int, int]:
    """
    UAV (x, y) → (col, row)
    输出格式如：(9,1) 表示屏幕格子
    - col: 1~9 从左到右
    - row: 1~7 从下到上
    """
    if not (0 <= x < GRID_ROWS and 0 <= y < GRID_COLS):
        raise ValueError(f"无人机坐标 ({x},{y}) 超出边界")
    
    col = GRID_COLS - y       # y=0 → 第9列
    row = x + 1               # x=0 → 第1行
    return (col, row)


def grid_index_to_pixel(col: int, row: int) -> Tuple[int, int]:
    """
    将 (列号, 行号) → 像素坐标（格子中心）
    - col: 1~9（左→右）
    - row: 1~7（下→上）
    """
    if not (1 <= col <= 9 and 1 <= row <= 7):
        raise ValueError(f"格子索引 ({col},{row}) 超出范围")
    
    col_index = col - 1         # 0-based
    row_index = row - 1

    pixel_x = A1_X + col_index * CELL_W
    pixel_y = B1_Y - row_index * CELL_H
    return (pixel_x, pixel_y)

def uav_to_pixel(x: int, y: int) -> Tuple[int, int]:
    """
    UAV 坐标 → 像素坐标（直接链式）
    """
    col, row = uav_to_grid_index(x, y)
    return grid_index_to_pixel(col, row)
def screen_to_uav_coord(col: int, row: int) -> Tuple[int, int]:
    """
    屏幕格子坐标 (col, row) → 无人机坐标 (x, y)
    - col: 1~9（左→右）
    - row: 1~7（下→上）
    """
    if not (1 <= col <= 9 and 1 <= row <= 7):
        raise ValueError("屏幕格子坐标超出范围")

    x = row - 1         # B1~B7 → x = 0~6
    y = 9 - col         # A9~A1 → y = 0~8
    return x, y
def uav_to_grid_str(x, y):
    col = 9 - y  # A9–A1 → y=0–8
    row = x + 1  # B1–B7 → x=0–6
    return f"A{col}B{row}"
