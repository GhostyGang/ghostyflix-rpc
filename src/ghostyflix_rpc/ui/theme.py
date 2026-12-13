from __future__ import annotations

import sys
from pathlib import Path

C = {
    'bg': '#0A0A0C',
    'sidebar': '#0E0E11',
    'panel': '#131317',
    'panel_alt': '#1A1A1F',
    'edge': '#25252C',
    'edge_hi': '#35353E',
    'text': '#F4F1EE',
    'muted': '#8F8B93',
    'dim': '#5E5B63',
    'orange': '#FF7628',
    'orange_hi': '#FF9A4D',
    'ember': '#FF4D0D',
    'amber': '#FFB300',
    'green': '#4ADE98',
    'red': '#FF6B66',
    'discord': '#1E1F22',
}


def resource_path(*parts: str) -> Path:
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[3]))
    return root.joinpath(*parts)


FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica Neue", sans-serif'
MONO_FAMILY = '"Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace'


def stylesheet() -> str:
    return f"""
* {{ font-family: {FONT_FAMILY}; font-size: 13px; color: {C['text']}; outline: 0; }}
QMainWindow, QWidget#root {{ background: {C['bg']}; }}
QWidget#sidebar {{ background: {C['sidebar']}; border-right: 1px solid {C['edge']}; }}
QWidget#pageHost {{ background: {C['bg']}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}

QLabel#pageTitle {{ font-size: 26px; font-weight: 700; }}
QLabel#pageSub {{ color: {C['muted']}; font-size: 13px; }}
QLabel#sectionTitle {{ font-size: 11px; font-weight: 700; color: {C['muted']}; letter-spacing: 1px; }}
QLabel#cardTitle {{ font-size: 15px; font-weight: 600; }}
QLabel#muted {{ color: {C['muted']}; }}
QLabel#hint {{ color: {C['muted']}; font-size: 12px; }}

QFrame#card {{ background: {C['panel']}; border: 1px solid {C['edge']}; border-radius: 14px; }}
QFrame#cardAlt {{ background: {C['panel_alt']}; border: 1px solid {C['edge']}; border-radius: 10px; }}
QFrame#divider {{ background: {C['edge']}; max-height: 1px; min-height: 1px; border: none; }}

QPushButton#nav {{
    text-align: left; padding: 11px 16px; border: none; border-radius: 10px;
    background: transparent; color: {C['muted']}; font-size: 13.5px; font-weight: 600;
}}
QPushButton#nav:hover {{ background: {C['panel']}; color: {C['text']}; }}
QPushButton#nav:checked {{ background: #1C130E; color: {C['orange_hi']}; }}

QPushButton {{
    background: {C['panel_alt']}; border: 1px solid {C['edge_hi']}; border-radius: 9px;
    padding: 9px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: #24242B; border-color: #46464F; }}
QPushButton:pressed {{ background: #1A1A1F; }}
QPushButton:disabled {{ color: {C['dim']}; background: {C['panel']}; border-color: {C['edge']}; }}
QPushButton[kind="primary"] {{
    border: none; color: #120904;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {C['ember']}, stop:0.55 {C['orange']}, stop:1 {C['amber']});
}}
QPushButton[kind="primary"]:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #FF6128, stop:0.55 {C['orange_hi']}, stop:1 #FFC233);
}}
QPushButton[kind="primary"]:disabled {{ background: #2A211B; color: {C['dim']}; }}
QPushButton[kind="danger"] {{ color: {C['red']}; }}
QPushButton[kind="link"] {{ border: none; background: transparent; color: {C['orange_hi']}; padding: 4px 2px; }}
QPushButton[kind="link"]:hover {{ color: {C['amber']}; background: transparent; }}

QLineEdit, QComboBox, QSpinBox {{
    background: {C['bg']}; border: 1px solid {C['edge_hi']}; border-radius: 9px;
    padding: 9px 12px; selection-background-color: {C['orange']}; selection-color: #120904;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {C['orange']}; }}
QLineEdit:disabled {{ color: {C['dim']}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{
    background: {C['panel_alt']}; border: 1px solid {C['edge_hi']}; selection-background-color: #2A1A12;
    selection-color: {C['orange_hi']}; padding: 4px; outline: 0;
}}

QSlider::groove:horizontal {{ height: 6px; background: {C['edge']}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {C['ember']}, stop:1 {C['amber']}); border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 16px; height: 16px; margin: -5px 0; border-radius: 8px; background: {C['text']};
    border: 2px solid {C['orange']};
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {C['edge_hi']}; border-radius: 3px; min-height: 36px; }}
QScrollBar::handle:vertical:hover {{ background: #4A4A55; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}

QCheckBox {{ spacing: 10px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid {C['edge_hi']}; background: {C['bg']}; }}
QCheckBox::indicator:checked {{ background: {C['orange']}; border-color: {C['orange']}; }}
QToolTip {{ background: {C['panel_alt']}; color: {C['text']}; border: 1px solid {C['edge_hi']}; padding: 6px 8px; }}
"""
