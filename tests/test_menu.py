# -*- coding: utf-8 -*-

import gc
import weakref

import pytest

from rumps.rumps import Menu, MenuItem, NSApp, SliderMenuItem, TextFieldMenuItem


def test_clear_releases_submenu_and_callback():
    menu = Menu()

    def populate():
        def on_click(sender):
            pass

        parent = MenuItem('Group')
        child = MenuItem('Open', callback=on_click)
        parent.add(child)
        menu.add(parent)
        return {'parent': weakref.ref(parent), 'child': weakref.ref(child),
                'callback': weakref.ref(on_click)}

    refs = populate()
    menu.clear()
    gc.collect()

    assert sorted(name for name, ref in refs.items() if ref() is not None) == []


@pytest.mark.parametrize('item_type', [MenuItem, SliderMenuItem, TextFieldMenuItem])
def test_delete_releases_item(item_type):
    menu = Menu()
    item = item_type('Open') if item_type is MenuItem else item_type()
    item.set_callback(lambda sender: None)
    menu['item'] = item
    ref = weakref.ref(item)
    del item

    del menu['item']
    gc.collect()

    assert ref() is None


def test_unused_item_without_callback_is_collectible():
    item = MenuItem('Unused')
    ref = weakref.ref(item)
    del item
    gc.collect()

    assert ref() is None


def test_clear_releases_item_hidden_by_same_title_lookup():
    menu = Menu()
    first = MenuItem('Open', callback=lambda sender: None)
    ref = weakref.ref(first)
    menu.add(first)
    menu.add(MenuItem('Open'))
    del first

    menu.clear()
    gc.collect()

    assert ref() is None


def test_same_title_items_keep_their_callbacks():
    menu = Menu()
    calls = []
    menu.add(MenuItem('Open', callback=lambda sender: calls.append(1)))
    menu.add(MenuItem('Open', callback=lambda sender: calls.append(2)))
    gc.collect()

    # The title lookup only returns the last item, but both are clickable.
    for sender in menu._menu.itemArray():
        NSApp.callback_(sender)
    assert calls == [1, 2]


@pytest.mark.parametrize('item_type, sender_attr', [
    (MenuItem, '_menuitem'),
    (SliderMenuItem, '_slider'),
    (TextFieldMenuItem, '_textfield'),
])
def test_reinserted_item_keeps_its_callback(item_type, sender_attr):
    menu = Menu()
    calls = []
    callback = calls.append
    item = item_type('Open') if item_type is MenuItem else item_type()
    item.set_callback(callback)
    menu.add(item)
    menu.clear()

    assert item.callback is callback
    menu.add(item)
    NSApp.callback_(getattr(item, sender_attr))
    assert len(calls) == 1
    assert calls[0] is item


def test_child_kept_after_parent_removal_can_be_reused():
    menu = Menu()
    calls = []
    child = MenuItem('Open', callback=calls.append)
    menu.update([('Group', [child])])
    del menu['Group']
    gc.collect()

    menu.add(child)
    NSApp.callback_(child._menuitem)
    assert len(calls) == 1
    assert calls[0] is child


def test_replacing_callback_releases_previous_function():
    item = MenuItem('Open', callback=lambda sender: None)
    previous = weakref.ref(item.callback)
    calls = []
    item.set_callback(calls.append)
    gc.collect()

    assert previous() is None
    NSApp.callback_(item._menuitem)
    assert len(calls) == 1
    assert calls[0] is item


def test_rebuilding_menu_only_keeps_current_items():
    menu = Menu()
    refs = []
    for _ in range(100):
        menu.clear()
        menu.add(MenuItem('Open', callback=lambda sender: None))
        refs.append(weakref.ref(menu['Open']))
    gc.collect()

    assert refs[-1]() is menu['Open']
    assert all(ref() is None for ref in refs[:-1])
