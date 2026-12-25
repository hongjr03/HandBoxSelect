import ctypes
import json
import os
import struct
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD_DIR = ROOT / "HandBoxSelect"
BALATRO_DIR = Path(r"D:\SteamLibrary\steamapps\common\Balatro")
BALATRO_EXE = BALATRO_DIR / "Balatro.exe"
LUA_DLL = BALATRO_DIR / "lua51.dll"

LUA_OK = 0
LUA_GLOBALSINDEX = -10002


def verify_metadata_and_patches():
    print("[1/3] Validating mod.json and lovely.toml...")
    mod_json_path = MOD_DIR / "mod.json"
    with mod_json_path.open("r", encoding="utf-8") as f:
        mod_meta = json.load(f)
    for key in ("id", "name", "version", "main_file", "config_file"):
        assert key in mod_meta and mod_meta[key], f"Missing mod.json key: {key}"
    assert (MOD_DIR / mod_meta["main_file"]).is_file(), "main_file missing"
    assert (MOD_DIR / mod_meta["config_file"]).is_file(), "config_file missing"
    print(f"  mod.json OK: {mod_meta['id']} v{mod_meta['version']}")

    manifest_path = MOD_DIR / "manifest.json"
    with manifest_path.open("r", encoding="utf-8") as f:
        ts_meta = json.load(f)
    for key in ("name", "version_number", "description", "dependencies"):
        assert key in ts_meta, f"Missing manifest.json key: {key}"
    assert isinstance(ts_meta["description"], str) and 0 < len(ts_meta["description"]) <= 250, (
        f"Thunderstore description must be 1..250 chars, got {len(ts_meta['description'])}"
    )
    assert isinstance(ts_meta["dependencies"], list), "manifest.json dependencies must be a list"
    print(f"  manifest.json OK: {ts_meta['name']} v{ts_meta['version_number']} (desc {len(ts_meta['description'])} chars)")

    icon_path = MOD_DIR / "icon.png"
    assert icon_path.is_file(), f"Missing icon.png at {icon_path}"
    icon_bytes = icon_path.read_bytes()
    assert icon_bytes[:8] == b"\x89PNG\r\n\x1a\n", "icon.png is not a valid PNG file"
    assert icon_bytes[12:16] == b"IHDR", "icon.png missing IHDR chunk"
    w, h = struct.unpack(">II", icon_bytes[16:24])
    assert (w, h) == (256, 256), f"icon.png must be 256x256, got {w}x{h}"
    print(f"  icon.png OK: {w}x{h} PNG ({len(icon_bytes)} bytes)")

    lovely_path = MOD_DIR / "lovely.toml"
    with lovely_path.open("rb") as f:
        lovely = tomllib.load(f)
    assert "manifest" in lovely and "patches" in lovely
    print(f"  lovely.toml parsed OK: {len(lovely['patches'])} patch entries")

    print("[2/3] Verifying Lovely patch targets and unique patterns against Balatro.exe...")
    assert BALATRO_EXE.is_file(), f"Balatro.exe not found at {BALATRO_EXE}"
    with zipfile.ZipFile(BALATRO_EXE, "r") as z:
        names = set(z.namelist())
        for idx, patch in enumerate(lovely["patches"], 1):
            if "module" in patch:
                m = patch["module"]
                src = MOD_DIR / m["source"]
                assert src.is_file(), f"Module source missing: {src}"
                assert m["before"] in names, f"Module 'before' target missing: {m['before']}"
                print(f"  Patch #{idx} [module] {m['name']} <- {m['source']} (before {m['before']}) OK")
            elif "pattern" in patch:
                p = patch["pattern"]
                target = p["target"]
                assert target in names, f"Pattern target missing: {target}"
                content = z.read(target).decode("utf-8", errors="replace").replace("\r\n", "\n")
                pat = p["pattern"].replace("\r\n", "\n")
                count = content.count(pat)
                assert count == 1, f"Patch #{idx} pattern in {target} matched {count} times (expected 1):\n{pat!r}"
                print(f"  Patch #{idx} [pattern] {target} ({p['position']}) matched exact count == 1 OK")
            else:
                raise AssertionError(f"Unsupported patch type in patch #{idx}: {patch.keys()}")


LUA_TEST_SCRIPT = r"""
local function assert_eq(actual, expected, msg)
    if actual ~= expected then
        error((msg or "assert_eq failed") .. ": expected " .. tostring(expected) .. ", got " .. tostring(actual), 2)
    end
end

local function assert_true(val, msg)
    if not val then
        error((msg or "assert_true failed") .. ": got " .. tostring(val), 2)
    end
end

local function assert_false(val, msg)
    if val then
        error((msg or "assert_false failed") .. ": got " .. tostring(val), 2)
    end
end

local function ids(list)
    local out = {}
    for i = 1, #list do out[i] = list[i].id end
    return table.concat(out, ",")
end

local sounds_played = {}
local r_queue_calls = 0
local key_down_map = {}
local mouse_down_map = { [1] = false, [2] = false }
local mouse_x, mouse_y = 0, 0
local draw_ops = {}
local orig_events = {}

function play_sound(name, pitch, vol)
    sounds_played[#sounds_played + 1] = { name = name, pitch = pitch, vol = vol }
end

love = {
    mouse = {
        getPosition = function() return mouse_x, mouse_y end,
        isDown = function(btn) return mouse_down_map[btn] == true end,
    },
    keyboard = {
        isDown = function(k) return key_down_map[k] == true end,
    },
    graphics = {
        push = function() draw_ops[#draw_ops + 1] = "push" end,
        pop = function() draw_ops[#draw_ops + 1] = "pop" end,
        setShader = function() end,
        setLineStyle = function() end,
        setLineWidth = function() end,
        setColor = function() end,
        rectangle = function(mode, x, y, w, h)
            draw_ops[#draw_ops + 1] = { op = "rect", mode = mode, x = x, y = y, w = w, h = h }
        end,
        getFont = function()
            return {
                getWidth = function(_, s) return #s * 8 end,
                getHeight = function() return 14 end,
            }
        end,
        getWidth = function() return 1280 end,
        getHeight = function() return 720 end,
        print = function(text)
            draw_ops[#draw_ops + 1] = { op = "print", text = text }
        end,
    },
    mousepressed = function(x, y, btn) orig_events[#orig_events + 1] = "mp:" .. tostring(btn) end,
    mousereleased = function(x, y, btn) orig_events[#orig_events + 1] = "mr:" .. tostring(btn) end,
    keypressed = function(k) orig_events[#orig_events + 1] = "kp:" .. tostring(k) end,
    update = function(dt) orig_events[#orig_events + 1] = "upd" end,
}

local function make_card(id, x, y, w, h)
    local c = {
        id = id,
        T = { x = x, y = y, w = w or 2, h = h or 2.8, r = 0 },
        VT = { x = x, y = y, w = w or 2, h = h or 2.8, r = 0 },
        container = nil,
        ability = {},
        highlighted = false,
        REMOVED = false,
        hover_stopped = 0,
        clicks = 0,
    }
    function c:highlight(val)
        self.highlighted = val and true or false
        if self.highlighted then
            self.VT.y = 5.4 -- simulate card lifting upward
        else
            self.VT.y = 6.0 -- resting y
        end
    end
    function c:stop_hover()
        self.hover_stopped = self.hover_stopped + 1
    end
    function c:click()
        self.clicks = self.clicks + 1
        if self.highlighted then
            self.area:remove_from_highlighted(self)
        else
            self.area:add_to_highlighted(self)
        end
    end
    return c
end

local function make_hand(cards, limit)
    local h = {
        cards = cards,
        highlighted = {},
        config = { highlighted_limit = limit or 5, type = "hand" },
        T = { x = 0, y = 6.0, w = 16, h = 2.8 },
    }
    for i = 1, #cards do
        cards[i].area = h
        cards[i].container = G.ROOM
    end
    function h:can_highlight(card)
        return not card.REMOVED
    end
    function h:add_to_highlighted(card, silent)
        for i = 1, #self.highlighted do
            if self.highlighted[i] == card then return end
        end
        if #self.highlighted >= self.config.highlighted_limit then
            card:highlight(false)
            return
        end
        self.highlighted[#self.highlighted + 1] = card
        card:highlight(true)
        if not silent then play_sound("cardSlide1") end
    end
    function h:remove_from_highlighted(card, force)
        if (not force) and card and card.ability and card.ability.forced_selection then
            return
        end
        for i = #self.highlighted, 1, -1 do
            if self.highlighted[i] == card then
                table.remove(self.highlighted, i)
                break
            end
        end
        card:highlight(false)
    end
    function h:unhighlight_all()
        for i = #self.highlighted, 1, -1 do
            if not (self.highlighted[i].ability and self.highlighted[i].ability.forced_selection) then
                self.highlighted[i]:highlight(false)
                table.remove(self.highlighted, i)
            end
        end
    end
    return h
end

local function reset_env(overlap_step, limit)
    key_down_map = {}
    mouse_down_map = { [1] = false, [2] = false }
    sounds_played = {}
    r_queue_calls = 0
    draw_ops = {}
    orig_events = {}
    mouse_x, mouse_y = 0, 0

    local room = { T = { x = 0, y = 0, w = 20, h = 15 } }
    G = {
        TILESIZE = 20,
        TILESCALE = 5, -- scale = 100 px per game unit for clean test math
        TIMERS = { REAL = 0 },
        ROOM = room,
        SETTINGS = { paused = false },
        OVERLAY_MENU = nil,
        screenwipe = nil,
        GAME = { STOP_USE = 0 },
        play = { cards = {} },
        STATES = {
            SELECTING_HAND = 1,
            HAND_PLAYED = 2,
            TAROT_PACK = 9,
            SPECTRAL_PACK = 15,
            SHOP = 5,
            BLIND_SELECT = 7,
        },
        STATE = 1,
        CONTROLLER = {
            locked = false,
            locks = {},
            hovering = { target = room },
            cursor_hover = { target = room },
            dragging = { target = nil },
            cursor_position = { x = 0, y = 0 },
            set_HID_flags = function() end,
            queue_R_cursor_press = function()
                r_queue_calls = r_queue_calls + 1
                if G.hand then G.hand:unhighlight_all() end
            end,
        },
    }

    local step = overlap_step or 2.2
    local cards = {}
    for i = 1, 7 do
        -- card width = 2.0 (200px), height = 2.8 (280px), y = 6.0 (600px..880px)
        cards[i] = make_card(i, 1.0 + (i - 1) * step, 6.0, 2.0, 2.8)
    end
    G.hand = make_hand(cards, limit or 5)
    hbs.cancel()
end

-- Load modules from injected paths via package.preload
package.preload["hand_box_select_config"] = assert(loadfile(MOD_DIR .. "/config.lua"))
hbs = assert(dofile(MOD_DIR .. "/box_select.lua"))
package.loaded["hand_box_select"] = hbs
assert_true(_G.HAND_BOX_SELECT == hbs, "global HAND_BOX_SELECT registered")
assert_true(hbs.config.enabled == true, "config loaded")
hbs.install_hooks()
hbs.install_hooks() -- idempotent check

-- Optional main.lua bridge check (without SMODS)
dofile(MOD_DIR .. "/main.lua")

-- Test runner helper
local passed = 0
local function test(name, fn)
    fn()
    passed = passed + 1
    print("  PASS: " .. name)
end

-- 1. Empty-space left-drag box selection
test("1. Empty-space left-drag selects intersected cards", function()
    reset_env(2.2, 5)
    -- cards: 1=[100..300], 2=[320..520], 3=[540..740]
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    assert_false(hbs.on_mousepressed(50, 500, 1), "empty left press passes through to vanilla")
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    assert_true(hbs.state.active, "drag became active")
    assert_eq(ids(G.hand.highlighted), "1,2,3", "cards 1,2,3 selected")
    mouse_down_map[1] = false
    hbs.on_mousereleased(600, 700, 1)
    assert_false(hbs.state.active, "drag ended")
    assert_eq(ids(G.hand.highlighted), "1,2,3", "cards remain selected")
end)

-- 2. Live preview & pull-back revert
test("2. Live preview updates and reverts when pulled back", function()
    reset_env(2.2, 5)
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1,2,3", "1,2,3 live selected")
    mouse_x, mouse_y = 350, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1,2", "card 3 reverted live")
    mouse_x, mouse_y = 60, 520
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "", "all reverted when box leaves cards")
    mouse_down_map[1] = false
    hbs.on_mousereleased(60, 520, 1)
end)

-- 3. Additive multi-group selection
test("3. Additive selection keeps previously selected cards", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[1], true)
    mouse_x, mouse_y = 530, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(530, 500, 1)
    mouse_x, mouse_y = 750, 700 -- card 3
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1,3", "card 1 preserved, card 3 added")
    mouse_down_map[1] = false
    hbs.on_mousereleased(750, 700, 1)
end)

-- 4. Smart toggle-off when all boxed cards are already selected
test("4. Smart toggle-off removes already-selected boxed group", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[1], true)
    G.hand:add_to_highlighted(G.hand.cards[2], true)
    G.hand:add_to_highlighted(G.hand.cards[3], true)
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 500, 700 -- cards 1,2 (both already selected)
    hbs.update(0.016)
    assert_eq(hbs.state.mode, "remove", "mode switched to remove")
    assert_eq(ids(G.hand.highlighted), "3", "cards 1,2 deselected, card 3 kept")
    mouse_down_map[1] = false
    hbs.on_mousereleased(500, 700, 1)
end)

-- 5. Highlight limit & drag-direction ordering (L->R vs R->L)
test("5. Highlight limit respects left-to-right and right-to-left drag order", function()
    reset_env(2.2, 5)
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 1700, 700
    hbs.update(0.016)
    assert_true(hbs.state.at_limit, "at_limit flagged")
    assert_eq(ids(G.hand.highlighted), "1,2,3,4,5", "L->R picks first 5")
    mouse_down_map[1] = false
    hbs.on_mousereleased(1700, 700, 1)

    reset_env(2.2, 5)
    mouse_x, mouse_y = 1700, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(1700, 500, 1)
    mouse_x, mouse_y = 50, 700
    hbs.update(0.016)
    assert_true(hbs.state.at_limit, "at_limit flagged R->L")
    assert_eq(ids(G.hand.highlighted), "7,6,5,4,3", "R->L picks rightmost 5")
    mouse_down_map[1] = false
    hbs.on_mousereleased(50, 700, 1)
end)

-- 6. Overlapping-card occlusion hit-test
test("6. Overlapping-card occlusion selects only visually exposed cards", function()
    -- step 1.0 => 100px visible strip per card (card width = 200px)
    -- card 1: [100..300], visible [100..200]
    -- card 2: [200..400], visible [200..300]
    -- card 3: [300..500], visible [300..400]
    reset_env(1.0, 5)
    local hit = hbs.get_cards_in_rect(110, 620, 195, 700)
    assert_eq(ids(hit), "1", "only card 1 exposed in [110..195]")
    local hit2 = hbs.get_cards_in_rect(210, 620, 295, 700)
    assert_eq(ids(hit2), "2", "only card 2 exposed in [210..295]")
    local hit3 = hbs.get_cards_in_rect(210, 620, 350, 700)
    assert_eq(ids(hit3), "2,3", "cards 2 and 3 exposed in [210..350]")
end)

-- 7. Anti-jitter vertical envelope when cards lift on highlight
test("7. Anti-jitter envelope prevents oscillation when highlighted card lifts", function()
    reset_env(2.2, 5)
    -- Box only touches bottom resting area y=[840..870] (card resting y=600..880, lifted y=540..820)
    mouse_x, mouse_y = 50, 840
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 840, 1)
    mouse_x, mouse_y = 250, 870
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1", "card 1 selected on frame 1")
    -- Card 1 is now lifted (VT.y = 540..820), update again with exact same box!
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1", "card 1 stays selected on frame 2 (no jitter)")
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1", "card 1 stays selected on frame 3")
    mouse_down_map[1] = false
    hbs.on_mousereleased(250, 870, 1)
end)

-- 8. Quick right-click still unhighlights all (vanilla behavior)
test("8. Quick right-click delegates to vanilla unhighlight_all", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[1], true)
    G.hand:add_to_highlighted(G.hand.cards[2], true)
    mouse_x, mouse_y = 150, 700
    mouse_down_map[2] = true
    assert_true(hbs.on_mousepressed(150, 700, 2), "right press deferred")
    assert_eq(ids(G.hand.highlighted), "1,2", "still highlighted while pressed")
    mouse_down_map[2] = false
    assert_true(hbs.on_mousereleased(153, 702, 2), "short right release handled")
    assert_eq(r_queue_calls, 1, "vanilla queue_R_cursor_press called once")
    assert_eq(ids(G.hand.highlighted), "", "all cards cleared on quick right click")
end)

-- 9. Right-drag starting directly ON a card box-selects without clearing
test("9. Right-drag starting on top of card box-selects cleanly", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[6], true)
    G.CONTROLLER.hovering.target = G.hand.cards[1]
    mouse_x, mouse_y = 150, 700
    mouse_down_map[2] = true
    assert_true(hbs.on_mousepressed(150, 700, 2), "right press suppressed vanilla")
    mouse_x, mouse_y = 600, 720
    hbs.update(0.016)
    assert_true(hbs.state.active, "right-drag became active")
    assert_true(G.hand.cards[1].hover_stopped >= 1, "hover popup suppressed during drag")
    assert_eq(ids(G.hand.highlighted), "6,1,2,3", "cards added while keeping 6")
    mouse_down_map[2] = false
    hbs.on_mousereleased(600, 720, 2)
    assert_eq(r_queue_calls, 0, "did not trigger unhighlight_all on drag")
end)

-- 10. Shift+Left-drag on cards box-selects; Shift+Left-click toggles single card
test("10. Shift+Left-drag selects & Shift+Left-click toggles single card", function()
    reset_env(2.2, 5)
    key_down_map["lshift"] = true
    G.CONTROLLER.hovering.target = G.hand.cards[1]
    -- Drag
    mouse_x, mouse_y = 150, 700
    mouse_down_map[1] = true
    assert_true(hbs.on_mousepressed(150, 700, 1), "shift+left press suppresses drag reorder")
    mouse_x, mouse_y = 600, 720
    hbs.update(0.016)
    assert_true(hbs.state.active, "shift+left drag active")
    assert_eq(ids(G.hand.highlighted), "1,2,3", "cards 1,2,3 selected via shift+left drag")
    mouse_down_map[1] = false
    hbs.on_mousereleased(600, 720, 1)

    -- Short click on card 4
    mouse_x, mouse_y = 800, 700
    mouse_down_map[1] = true
    assert_true(hbs.on_mousepressed(800, 700, 1), "shift+left press handled")
    mouse_down_map[1] = false
    assert_true(hbs.on_mousereleased(802, 701, 1), "shift+left short release handled")
    assert_eq(G.hand.cards[4].clicks, 1, "single card click forwarded")
    assert_eq(ids(G.hand.highlighted), "1,2,3,4", "card 4 toggled on")
end)

-- 11. Ctrl replace & Alt force-deselect
test("11. Ctrl replaces selection and Alt forces deselect", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[1], true)
    G.hand:add_to_highlighted(G.hand.cards[2], true)
    key_down_map["lctrl"] = true
    mouse_x, mouse_y = 530, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(530, 500, 1)
    mouse_x, mouse_y = 950, 700 -- cards 3,4 (card 5 starts at 980)
    hbs.update(0.016)
    assert_eq(hbs.state.mode, "replace", "mode is replace")
    assert_eq(ids(G.hand.highlighted), "3,4", "replaced with 3,4")
    mouse_down_map[1] = false
    hbs.on_mousereleased(950, 700, 1)

    -- Alt force-deselect even when box includes unselected card 5
    key_down_map["lctrl"] = false
    key_down_map["lalt"] = true
    mouse_x, mouse_y = 530, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(530, 500, 1)
    mouse_x, mouse_y = 1200, 700 -- cards 3,4,5
    hbs.update(0.016)
    assert_eq(hbs.state.mode, "remove", "mode forced to remove by Alt")
    assert_eq(ids(G.hand.highlighted), "", "cards 3,4 removed")
    mouse_down_map[1] = false
    hbs.on_mousereleased(1200, 700, 1)
end)

-- 12. Cerulean Bell forced_selection protection
test("12. Forced selection card is protected from replace and remove", function()
    reset_env(2.2, 5)
    G.hand.cards[1].ability.forced_selection = true
    G.hand:add_to_highlighted(G.hand.cards[1], true)
    G.hand:add_to_highlighted(G.hand.cards[2], true)

    -- Ctrl replace with 3,4 must keep forced card 1
    key_down_map["lctrl"] = true
    mouse_x, mouse_y = 530, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(530, 500, 1)
    mouse_x, mouse_y = 950, 700 -- cards 3,4 (card 5 starts at 980)
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1,3,4", "forced card 1 kept during replace")
    mouse_down_map[1] = false
    hbs.on_mousereleased(950, 700, 1)

    -- Alt remove over card 1 must keep forced card 1
    key_down_map["lctrl"] = false
    key_down_map["lalt"] = true
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 250, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "1,3,4", "forced card 1 cannot be removed")
    mouse_down_map[1] = false
    hbs.on_mousereleased(250, 700, 1)
end)

-- 13. Escape and right-click cancel active left-drag & restore snapshot
test("13. Escape and right-click cancel drag and restore snapshot", function()
    reset_env(2.2, 5)
    G.hand:add_to_highlighted(G.hand.cards[7], true)
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "7,1,2,3", "modified during drag")
    assert_true(hbs.on_keypressed("escape"), "escape consumed")
    assert_false(hbs.state.active, "drag cancelled")
    assert_eq(ids(G.hand.highlighted), "7", "snapshot restored on Escape")

    -- Right-click cancel
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "7,1,2,3", "modified again")
    assert_true(hbs.on_mousepressed(600, 700, 2), "right click consumed to cancel")
    assert_false(hbs.state.active, "drag cancelled by right click")
    assert_eq(ids(G.hand.highlighted), "7", "snapshot restored on right click")
end)

-- 14. Inactive states & draw badge sanity
test("14. Blocked in shop/paused/overlay/playing; draw renders pill & box", function()
    reset_env(2.2, 5)
    G.STATE = G.STATES.SHOP
    assert_false(hbs.can_box_select(), "blocked in SHOP")
    G.STATE = G.STATES.SELECTING_HAND
    G.SETTINGS.paused = true
    assert_false(hbs.can_box_select(), "blocked when paused")
    G.SETTINGS.paused = false
    G.OVERLAY_MENU = {}
    assert_false(hbs.can_box_select(), "blocked with overlay")
    G.OVERLAY_MENU = nil
    G.play.cards = { {} }
    assert_false(hbs.can_box_select(), "blocked while play cards active")
    G.play.cards = {}
    G.STATE = G.STATES.TAROT_PACK
    assert_true(hbs.can_box_select(), "allowed in TAROT_PACK")

    -- Draw test while active
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    draw_ops = {}
    hbs.draw()
    assert_true(#draw_ops >= 5, "draw emitted box and counter pill ops")
    local saw_badge = false
    for i = 1, #draw_ops do
        if type(draw_ops[i]) == "table" and draw_ops[i].op == "print" and draw_ops[i].text == "3/5" then
            saw_badge = true
        end
    end
    assert_true(saw_badge, "counter badge rendered 3/5")
    assert_true(#sounds_played >= 1, "slide sound played")
    mouse_down_map[1] = false
    hbs.on_mousereleased(600, 700, 1)

    -- Test live_preview = false applies on release
    reset_env(2.2, 5)
    hbs.config.live_preview = false
    mouse_x, mouse_y = 50, 500
    mouse_down_map[1] = true
    hbs.on_mousepressed(50, 500, 1)
    mouse_x, mouse_y = 600, 700
    hbs.update(0.016)
    assert_eq(ids(G.hand.highlighted), "", "live_preview=false defers highlight")
    mouse_down_map[1] = false
    hbs.on_mousereleased(600, 700, 1)
    assert_eq(ids(G.hand.highlighted), "1,2,3", "highlights applied on release")
    hbs.config.live_preview = true
end)

-- 15. Optional SMODS config_tab renders cleanly in both English and Chinese
test("15. SMODS config_tab supports English and Chinese localization", function()
    reset_env(2.2, 5)
    local created_labels = {}
    G.UIT = { ROOT = "ROOT" }
    G.C = { BLACK = { 0, 0, 0, 1 } }
    create_toggle = function(args)
        created_labels[#created_labels + 1] = args.label
        return { label = args.label, ref_value = args.ref_value }
    end

    -- English
    G.SETTINGS.language = "en-us"
    created_labels = {}
    SMODS = { current_mod = { config = {} } }
    dofile(MOD_DIR .. "/main.lua")
    local tab_en = SMODS.current_mod.config_tab()
    assert_true(type(tab_en) == "table" and tab_en.n == "ROOT", "EN config_tab root valid")
    assert_eq(#tab_en.nodes, 7, "EN config_tab has 7 toggles")
    assert_eq(created_labels[1], "Enable Box Select", "EN first toggle label")

    -- Chinese
    G.SETTINGS.language = "zh_CN"
    created_labels = {}
    SMODS = { current_mod = { config = {} } }
    dofile(MOD_DIR .. "/main.lua")
    local tab_zh = SMODS.current_mod.config_tab()
    assert_true(type(tab_zh) == "table" and tab_zh.n == "ROOT", "ZH config_tab root valid")
    assert_eq(#tab_zh.nodes, 7, "ZH config_tab has 7 toggles")
    assert_eq(created_labels[1], "启用手牌框选", "ZH first toggle label")

    SMODS = nil
    create_toggle = nil
end)

print("ALL_LUA_TESTS_PASSED=" .. tostring(passed))
"""


def run_lua_tests():
    print("[3/3] Running LuaJIT 5.1 syntax checks & behavioral tests using Balatro's lua51.dll...")
    assert LUA_DLL.is_file(), f"lua51.dll not found at {LUA_DLL}"
    os.add_dll_directory(str(BALATRO_DIR))
    lua = ctypes.CDLL(str(LUA_DLL))

    lua.luaL_newstate.restype = ctypes.c_void_p
    lua.luaL_openlibs.argtypes = [ctypes.c_void_p]
    lua.luaL_loadfile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lua.luaL_loadfile.restype = ctypes.c_int
    lua.luaL_loadbuffer.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p]
    lua.luaL_loadbuffer.restype = ctypes.c_int
    lua.lua_pcall.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lua.lua_pcall.restype = ctypes.c_int
    lua.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_size_t)]
    lua.lua_tolstring.restype = ctypes.c_char_p
    lua.lua_pushstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lua.lua_setfield.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p]
    lua.lua_close.argtypes = [ctypes.c_void_p]

    L = lua.luaL_newstate()
    assert L, "Failed to create LuaJIT state"
    try:
        lua.luaL_openlibs(L)

        def get_err():
            length = ctypes.c_size_t(0)
            msg = lua.lua_tolstring(L, -1, ctypes.byref(length))
            return msg.decode("utf-8", errors="replace") if msg else "<unknown lua error>"

        # Syntax-check every .lua file in HandBoxSelect
        for fname in ("config.lua", "box_select.lua", "main.lua"):
            fpath = str(MOD_DIR / fname).encode("utf-8")
            rc = lua.luaL_loadfile(L, fpath)
            if rc != LUA_OK:
                raise RuntimeError(f"Lua syntax error in {fname}: {get_err()}")
            print(f"  Syntax OK: {fname}")

        # Set MOD_DIR global
        mod_dir_str = str(MOD_DIR).replace("\\", "/").encode("utf-8")
        lua.lua_pushstring(L, mod_dir_str)
        lua.lua_setfield(L, LUA_GLOBALSINDEX, b"MOD_DIR")

        # Run test script
        buf = LUA_TEST_SCRIPT.encode("utf-8")
        rc = lua.luaL_loadbuffer(L, buf, len(buf), b"run_tests")
        if rc != LUA_OK:
            raise RuntimeError(f"Test script load error: {get_err()}")
        rc = lua.lua_pcall(L, 0, 0, 0)
        if rc != LUA_OK:
            raise RuntimeError(f"Test script runtime error: {get_err()}")
    finally:
        lua.lua_close(L)


def main():
    verify_metadata_and_patches()
    run_lua_tests()
    print("\nSUCCESS: All metadata, Lovely patch pattern, syntax, and behavioral tests passed!")


if __name__ == "__main__":
    main()
