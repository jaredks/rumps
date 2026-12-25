# -*- coding: utf-8 -*-

import pytest

from rumps.rumps import Menu, MenuItem


@pytest.mark.parametrize('options, removed, remaining', [
    ({}, 'B', 'A'),
    ({'last': False}, 'A', 'B'),
])
def test_popitem_removes_native_item(options, removed, remaining):
    menu = Menu()
    menu.add('A')
    menu.add('B')
    expected = menu[removed]

    key, item = menu.popitem(**options)

    assert key == removed
    assert item is expected
    assert list(menu) == [remaining]
    assert [entry.title() for entry in menu._menu.itemArray()] == [remaining]


def test_popitem_detaches_submenu_item():
    parent = MenuItem('Group')
    parent.add('Open')

    key, item = parent.popitem()

    assert key == 'Open'
    assert item._menuitem.menu() is None


def test_popitem_empty_menu():
    with pytest.raises(KeyError):
        Menu().popitem()
