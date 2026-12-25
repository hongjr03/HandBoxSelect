local M = {}

local DEFAULT_CONFIG = {
    enabled = true,
    enable_right_drag = true,
    enable_shift_left_drag = true,
    drag_threshold = 8,
    live_preview = true,
    show_counter = true,
    play_sounds = true,
    suppress_hover_popup = true,
    box_line_width = 2.5,
    box_corner_radius = 6,
    colors = {
        add = { 0.25, 0.72, 1.0 },
        remove = { 0.996, 0.373, 0.333 },
        replace = { 0.996, 0.78, 0.25 },
        limit = { 0.996, 0.78, 0.25 },
    },
}

local function deep_copy(src)
    if type(src) ~= "table" then return src end
    local out = {}
    for k, v in pairs(src) do
        out[k] = deep_copy(v)
    end
    return out
end

local function merge_table(dst, src)
    if type(src) ~= "table" then return dst end
    for k, v in pairs(src) do
        if type(v) == "table" and type(dst[k]) == "table" then
            merge_table(dst[k], v)
        else
            dst[k] = deep_copy(v)
        end
    end
    return dst
end

M.config = deep_copy(DEFAULT_CONFIG)
do
    local ok, loaded = pcall(require, "hand_box_select_config")
    if ok and type(loaded) == "table" then
        merge_table(M.config, loaded)
    end
end

function M.set_config(cfg)
    if type(cfg) == "table" then
        merge_table(M.config, cfg)
    end
end

M.state = {
    pending = false,
    active = false,
    button = nil,
    suppress_vanilla = false,
    press_card = nil,
    start_x = 0,
    start_y = 0,
    cur_x = 0,
    cur_y = 0,
    snapshot = nil,
    mode = "add",
    desired_cards = nil,
    at_limit = false,
}

M._hooked = false

local function clear_state()
    local s = M.state
    s.pending = false
    s.active = false
    s.button = nil
    s.suppress_vanilla = false
    s.press_card = nil
    s.start_x = 0
    s.start_y = 0
    s.cur_x = 0
    s.cur_y = 0
    s.snapshot = nil
    s.mode = "add"
    s.desired_cards = nil
    s.at_limit = false
end

local function is_key_down(...)
    if not (love and love.keyboard and love.keyboard.isDown) then
        return false
    end
    for i = 1, select("#", ...) do
        local key = select(i, ...)
        local ok, down = pcall(love.keyboard.isDown, key)
        if ok and down then
            return true
        end
    end
    return false
end

local function is_shift_down()
    return is_key_down("lshift", "rshift")
end

local function is_ctrl_down()
    return is_key_down("lctrl", "rctrl")
end

local function is_alt_down()
    return is_key_down("lalt", "ralt")
end

local function is_forced_card(card)
    return card and card.ability and card.ability.forced_selection and true or false
end

local function get_scale()
    local ts = (G and G.TILESCALE) or 1
    local sz = (G and G.TILESIZE) or 1
    return ts * sz
end

local function get_mouse_pos(fallback_x, fallback_y)
    if love and love.mouse and love.mouse.getPosition then
        local mx, my = love.mouse.getPosition()
        if mx and my then
            return mx, my
        end
    end
    if G and G.CONTROLLER and G.CONTROLLER.cursor_position then
        return G.CONTROLLER.cursor_position.x or fallback_x or 0,
               G.CONTROLLER.cursor_position.y or fallback_y or 0
    end
    return fallback_x or 0, fallback_y or 0
end

local function get_highlight_limit()
    if G and G.hand and G.hand.config and G.hand.config.highlighted_limit then
        return G.hand.config.highlighted_limit
    end
    return 5
end

local function is_card_selectable(card)
    if not card or card.REMOVED then return false end
    if G and G.hand and G.hand.can_highlight then
        return G.hand:can_highlight(card) and true or false
    end
    return true
end

local function rects_intersect(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2)
    return ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1
end

local function point_in_rect(px, py, x1, y1, x2, y2)
    return px >= x1 and px <= x2 and py >= y1 and py <= y2
end

local function is_allowed_state()
    if not (G and G.STATES) then return false end
    local st = G.STATE
    if st == G.STATES.SELECTING_HAND then return true end
    if G.STATES.TAROT_PACK and st == G.STATES.TAROT_PACK then return true end
    if G.STATES.SPECTRAL_PACK and st == G.STATES.SPECTRAL_PACK then return true end
    if G.STATES.SMODS_BOOSTER_OPENED and st == G.STATES.SMODS_BOOSTER_OPENED then return true end
    return false
end

function M.can_box_select()
    if not (M.config and M.config.enabled) then return false end
    if not (G and G.CONTROLLER and G.hand and G.hand.cards and #G.hand.cards > 0) then
        return false
    end
    if not (G.SETTINGS and not G.SETTINGS.paused) then return false end
    if G.OVERLAY_MENU or G.screenwipe then return false end
    if G.CONTROLLER.locked then return false end
    if G.CONTROLLER.locks and G.CONTROLLER.locks.frame then return false end
    if G.GAME and G.GAME.STOP_USE and G.GAME.STOP_USE > 0 then return false end
    if G.play and G.play.cards and #G.play.cards > 0 then return false end
    if not is_allowed_state() then return false end
    return true
end

function M.get_card_screen_rect(card)
    if not (card and (card.VT or card.T)) then return nil end
    local scale = get_scale()
    local cx, cy = 0, 0
    if card.container and card.container ~= card and card.container.T then
        cx = card.container.T.x or 0
        cy = card.container.T.y or 0
    end

    local t = card.VT or card.T
    local tx = t.x or 0
    local ty = t.y or 0
    local tw = t.w or (card.T and card.T.w) or 0
    local th = t.h or (card.T and card.T.h) or 0

    local x1 = (tx + cx) * scale
    local x2 = (tx + tw + cx) * scale
    local vy1 = (ty + cy) * scale
    local vy2 = (ty + th + cy) * scale

    local rest_y = vy1
    local rest_y2 = vy2
    if G and G.hand and G.hand.T then
        local base_h = (card.T and card.T.h) or th
        rest_y = (G.hand.T.y + (G.hand.T.h or 0) * 0.5 - base_h * 0.5 + cy) * scale
        rest_y2 = rest_y + base_h * scale
    end

    -- 纵向包络同时覆盖“静息位置”和“抬起位置”，避免卡牌抬起后脱离框选区导致抖动
    local env_y1 = math.min(vy1, rest_y)
    local env_y2 = math.max(vy2, rest_y2)

    return x1, vy1, x2, vy2, env_y1, env_y2
end

function M.find_hand_card_at(x, y)
    if not (G and G.hand and G.hand.cards) then return nil end
    local cards = G.hand.cards
    -- 从右向左遍历（cardarea.lua:358-364 绘制顺序为从左向右，右侧卡牌在最上层）
    for i = #cards, 1, -1 do
        local card = cards[i]
        if card and not card.REMOVED then
            local x1, vy1, x2, vy2 = M.get_card_screen_rect(card)
            if x1 and point_in_rect(x, y, x1, vy1, x2, vy2) then
                return card
            end
        end
    end
    return nil
end

function M.is_point_on_empty_space(x, y)
    if not (G and G.CONTROLLER) then return false end
    local hovering = G.CONTROLLER.hovering and G.CONTROLLER.hovering.target
    if hovering ~= nil and hovering ~= G.ROOM then
        return false
    end
    local cursor_hover = G.CONTROLLER.cursor_hover and G.CONTROLLER.cursor_hover.target
    if cursor_hover ~= nil and cursor_hover ~= G.ROOM then
        return false
    end
    local dragging = G.CONTROLLER.dragging and G.CONTROLLER.dragging.target
    if dragging ~= nil then
        return false
    end
    if M.find_hand_card_at(x, y) ~= nil then
        return false
    end
    return true
end

local function is_shift_drag_target_valid(x, y)
    if M.find_hand_card_at(x, y) ~= nil then
        return true
    end
    return M.is_point_on_empty_space(x, y)
end

local function capture_snapshot(hand)
    local list = {}
    local set = {}
    if hand and hand.highlighted then
        for i = 1, #hand.highlighted do
            local card = hand.highlighted[i]
            if card and not card.REMOVED then
                list[#list + 1] = card
                set[card] = true
            end
        end
    end
    return { list = list, set = set }
end

function M.get_cards_in_rect(start_x, start_y, cur_x, cur_y)
    local result = {}
    if not (G and G.hand and G.hand.cards) then return result end

    local rx1 = math.min(start_x, cur_x)
    local rx2 = math.max(start_x, cur_x)
    local ry1 = math.min(start_y, cur_y)
    local ry2 = math.max(start_y, cur_y)

    local cards = G.hand.cards
    local n = #cards

    for i = 1, n do
        local card = cards[i]
        if is_card_selectable(card) then
            local x1, vy1, x2, _, env_y1, env_y2 = M.get_card_screen_rect(card)
            if x1 then
                local hit = false
                if i < n and cards[i + 1] and not cards[i + 1].REMOVED then
                    local nx1, nvy1, nx2 = M.get_card_screen_rect(cards[i + 1])
                    if nx1 then
                        -- 未被右侧相邻牌遮挡的左侧可见条带
                        local left_x2 = math.min(x2, nx1)
                        if left_x2 > x1 and rects_intersect(rx1, ry1, rx2, ry2, x1, env_y1, left_x2, env_y2) then
                            hit = true
                        end
                        -- 若该牌因某种原因超出右侧相邻牌右边缘（例如拖拽换位瞬间）
                        if not hit and nx2 < x2 and rects_intersect(rx1, ry1, rx2, ry2, math.max(x1, nx2), env_y1, x2, env_y2) then
                            hit = true
                        end
                        -- 未被右侧相邻牌遮挡的顶部露出条带（如该牌已抬起而右侧未抬起）
                        if not hit and vy1 < nvy1 and rects_intersect(rx1, ry1, rx2, ry2, x1, vy1, x2, nvy1) then
                            hit = true
                        end
                    else
                        hit = rects_intersect(rx1, ry1, rx2, ry2, x1, env_y1, x2, env_y2)
                    end
                else
                    hit = rects_intersect(rx1, ry1, rx2, ry2, x1, env_y1, x2, env_y2)
                end

                if hit then
                    result[#result + 1] = card
                end
            end
        end
    end

    -- 拖拽方向决定添加顺序：从右向左拖拽时按从右向左顺序入列
    if cur_x < start_x and #result > 1 then
        local i, j = 1, #result
        while i < j do
            result[i], result[j] = result[j], result[i]
            i = i + 1
            j = j - 1
        end
    end

    return result
end

local function compute_desired_selection(snapshot, boxed)
    local limit = get_highlight_limit()
    local snap_list = (snapshot and snapshot.list) or {}
    local snap_set = (snapshot and snapshot.set) or {}

    local mode
    if is_alt_down() then
        mode = "remove"
    elseif is_ctrl_down() then
        mode = "replace"
    else
        -- 智能切换：如果框选到的所有牌在拖拽前都已经选中，则本次为取消选中；否则为添加选中
        if #boxed > 0 then
            local all_selected = true
            for i = 1, #boxed do
                if not snap_set[boxed[i]] then
                    all_selected = false
                    break
                end
            end
            mode = all_selected and "remove" or "add"
        else
            mode = "add"
        end
    end

    local desired = {}
    local desired_set = {}
    local at_limit = false

    local function push_card(card)
        if not card or card.REMOVED or desired_set[card] then return end
        if #desired >= limit then
            at_limit = true
            return
        end
        desired[#desired + 1] = card
        desired_set[card] = true
    end

    if mode == "add" then
        for i = 1, #snap_list do
            push_card(snap_list[i])
        end
        for i = 1, #boxed do
            push_card(boxed[i])
        end
    elseif mode == "remove" then
        local boxed_set = {}
        for i = 1, #boxed do
            boxed_set[boxed[i]] = true
        end
        for i = 1, #snap_list do
            local card = snap_list[i]
            if not boxed_set[card] or is_forced_card(card) then
                push_card(card)
            end
        end
    else -- "replace"
        -- 强制选中牌（如天蓝铃铛）绝不可被移除
        for i = 1, #snap_list do
            local card = snap_list[i]
            if is_forced_card(card) then
                push_card(card)
            end
        end
        for i = 1, #boxed do
            push_card(boxed[i])
        end
    end

    return desired, desired_set, mode, at_limit
end

local function apply_selection(desired_list, desired_set, play_sfx)
    if not (G and G.hand and G.hand.highlighted) then return false end
    local hand = G.hand

    local to_remove = {}
    local cur_set = {}
    for i = 1, #hand.highlighted do
        local card = hand.highlighted[i]
        cur_set[card] = true
        if not desired_set[card] and not is_forced_card(card) then
            to_remove[#to_remove + 1] = card
        end
    end

    local to_add = {}
    for i = 1, #desired_list do
        local card = desired_list[i]
        if not cur_set[card] and not card.REMOVED then
            to_add[#to_add + 1] = card
        end
    end

    local removed_count = 0
    for i = 1, #to_remove do
        hand:remove_from_highlighted(to_remove[i])
        removed_count = removed_count + 1
    end

    local added_count = 0
    for i = 1, #to_add do
        hand:add_to_highlighted(to_add[i], true)
        added_count = added_count + 1
    end

    local changed = (removed_count > 0) or (added_count > 0)
    if changed and play_sfx and M.config.play_sounds and type(play_sound) == "function" then
        if added_count >= removed_count and added_count > 0 then
            local count = #hand.highlighted
            play_sound("cardSlide1", 0.95 + 0.04 * count, 0.5)
        elseif removed_count > 0 then
            play_sound("cardSlide2", nil, 0.3)
        end
    end

    return changed
end

function M.cancel()
    local s = M.state
    if s.active and s.snapshot and G and G.hand then
        apply_selection(s.snapshot.list, s.snapshot.set, false)
    end
    clear_state()
end

function M.on_mousepressed(x, y, button)
    local s = M.state

    if button == 1 then
        if s.active then return true end
        if not M.can_box_select() then return false end

        local shift_down = is_shift_down()
        if M.config.enable_shift_left_drag and shift_down and is_shift_drag_target_valid(x, y) then
            clear_state()
            s.pending = true
            s.button = 1
            s.suppress_vanilla = true
            s.press_card = M.find_hand_card_at(x, y)
            s.start_x = x
            s.start_y = y
            s.cur_x = x
            s.cur_y = y
            return true
        elseif M.is_point_on_empty_space(x, y) then
            clear_state()
            s.pending = true
            s.button = 1
            s.suppress_vanilla = false
            s.press_card = nil
            s.start_x = x
            s.start_y = y
            s.cur_x = x
            s.cur_y = y
            return false
        end
        return false
    end

    if button == 2 then
        -- 左键框选进行中时，点击右键取消本次框选并恢复快照
        if s.active and s.button == 1 then
            M.cancel()
            return true
        end
        if s.active then return true end
        if M.config.enable_right_drag and M.can_box_select() then
            clear_state()
            s.pending = true
            s.button = 2
            s.suppress_vanilla = true
            s.press_card = nil
            s.start_x = x
            s.start_y = y
            s.cur_x = x
            s.cur_y = y
            return true
        end
        return false
    end

    return false
end

function M.on_keypressed(key)
    if key == "escape" and M.state.active then
        M.cancel()
        return true
    end
    return false
end

local function update_active_selection(play_sfx)
    local s = M.state
    local boxed = M.get_cards_in_rect(s.start_x, s.start_y, s.cur_x, s.cur_y)
    local desired, desired_set, mode, at_limit = compute_desired_selection(s.snapshot, boxed)
    s.desired_cards = desired
    s.mode = mode
    s.at_limit = at_limit

    if M.config.live_preview then
        apply_selection(desired, desired_set, play_sfx)
    end
    return desired, desired_set
end

function M.on_mousereleased(x, y, button)
    local s = M.state
    if not (s.pending or s.active) then return false end
    if button ~= s.button then return false end

    if s.active then
        s.cur_x = x or s.cur_x
        s.cur_y = y or s.cur_y
        local desired, desired_set = update_active_selection(true)
        if not M.config.live_preview then
            apply_selection(desired, desired_set, true)
        end
        local suppress = s.suppress_vanilla
        clear_state()
        return suppress
    end

    -- 未达到拖拽阈值，视为短按点击
    local was_btn = s.button
    local suppress = s.suppress_vanilla
    local press_card = s.press_card
    clear_state()

    if was_btn == 2 then
        if G and G.CONTROLLER and G.CONTROLLER.queue_R_cursor_press then
            G.CONTROLLER:queue_R_cursor_press(x, y)
        end
        return true
    end

    if was_btn == 1 and suppress then
        if press_card and not press_card.REMOVED and press_card.click then
            press_card:click()
        end
        return true
    end

    return false
end

function M.update(dt)
    local s = M.state
    if not (s.pending or s.active) then return end

    if not M.can_box_select() then
        M.cancel()
        return
    end

    local mx, my = get_mouse_pos(s.cur_x, s.cur_y)

    -- 防止窗口失焦或错过 mousereleased 事件造成状态卡死
    if love and love.mouse and love.mouse.isDown and s.button then
        local ok, down = pcall(love.mouse.isDown, s.button)
        if ok and not down then
            M.on_mousereleased(mx, my, s.button)
            return
        end
    end

    s.cur_x = mx
    s.cur_y = my

    if s.pending and not s.active then
        local dx = mx - s.start_x
        local dy = my - s.start_y
        local threshold = M.config.drag_threshold or 8
        if (dx * dx + dy * dy) >= (threshold * threshold) then
            s.active = true
            s.snapshot = capture_snapshot(G.hand)
        else
            return
        end
    end

    if s.active then
        if M.config.suppress_hover_popup and G and G.CONTROLLER and G.CONTROLLER.hovering then
            local target = G.CONTROLLER.hovering.target
            if target and target.area == G.hand and target.stop_hover then
                target:stop_hover()
            end
        end
        update_active_selection(true)
    end
end

function M.draw()
    local s = M.state
    if not s.active then return end
    if not (love and love.graphics) then return end

    local lg = love.graphics
    local x = math.min(s.start_x, s.cur_x)
    local y = math.min(s.start_y, s.cur_y)
    local w = math.abs(s.cur_x - s.start_x)
    local h = math.abs(s.cur_y - s.start_y)
    if w < 1 and h < 1 then return end

    local colors = M.config.colors or DEFAULT_CONFIG.colors
    local col = colors[s.mode] or colors.add or { 0.25, 0.72, 1.0 }
    if s.at_limit and (s.mode == "add" or s.mode == "replace") and colors.limit then
        local pulse = 0.5 + 0.5 * math.sin((G and G.TIMERS and G.TIMERS.REAL or 0) * 8)
        local lc = colors.limit
        col = {
            col[1] + (lc[1] - col[1]) * (0.45 + 0.4 * pulse),
            col[2] + (lc[2] - col[2]) * (0.45 + 0.4 * pulse),
            col[3] + (lc[3] - col[3]) * (0.45 + 0.4 * pulse),
        }
    end

    local r = math.min(M.config.box_corner_radius or 6, w * 0.5, h * 0.5)
    local lw = M.config.box_line_width or 2.5

    lg.push("all")
    lg.setShader()
    if lg.setLineStyle then
        lg.setLineStyle("smooth")
    end

    -- 半透明填充背景
    lg.setColor(col[1], col[2], col[3], 0.16)
    lg.rectangle("fill", x, y, w, h, r, r)

    -- 外层锐利描边
    lg.setLineWidth(lw)
    lg.setColor(col[1], col[2], col[3], 0.92)
    lg.rectangle("line", x, y, w, h, r, r)

    -- 内层高光细描边，提升对比度
    if w > 6 and h > 6 then
        lg.setLineWidth(1)
        lg.setColor(1, 1, 1, 0.35)
        lg.rectangle("line", x + 2, y + 2, w - 4, h - 4, math.max(0, r - 2), math.max(0, r - 2))
    end

    -- 胶囊计数角标
    if M.config.show_counter and (w > 24 or h > 24) then
        local count = (s.desired_cards and #s.desired_cards)
            or (G and G.hand and G.hand.highlighted and #G.hand.highlighted)
            or 0
        local limit = get_highlight_limit()
        local label = tostring(count) .. "/" .. tostring(limit)

        local font = lg.getFont and lg.getFont() or nil
        local tw = (font and font.getWidth and font:getWidth(label)) or (#label * 8)
        local th = (font and font.getHeight and font:getHeight()) or 16
        local pad_x, pad_y = 8, 3
        local bw = tw + pad_x * 2
        local bh = th + pad_y * 2

        local bx = s.cur_x + 12
        local by = s.cur_y - bh - 10
        local sw = (lg.getWidth and lg.getWidth()) or 1280
        local sh = (lg.getHeight and lg.getHeight()) or 720

        if bx + bw > sw - 6 then bx = s.cur_x - bw - 12 end
        if bx < 6 then bx = 6 end
        if by < 6 then by = s.cur_y + 14 end
        if by + bh > sh - 6 then by = sh - bh - 6 end

        local br = bh * 0.5
        lg.setColor(0.08, 0.1, 0.14, 0.86)
        lg.rectangle("fill", bx, by, bw, bh, br, br)
        lg.setLineWidth(1.5)
        lg.setColor(col[1], col[2], col[3], 0.95)
        lg.rectangle("line", bx, by, bw, bh, br, br)
        lg.setColor(1, 1, 1, 0.98)
        lg.print(label, bx + pad_x, by + pad_y)
    end

    lg.pop()
end

function M.install_hooks()
    if M._hooked then return end
    if not love then return end
    M._hooked = true

    local orig_mousepressed = love.mousepressed
    love.mousepressed = function(x, y, button, touch, ...)
        local handled = M.on_mousepressed(x, y, button)
        if handled then
            if G and G.CONTROLLER and G.CONTROLLER.set_HID_flags then
                G.CONTROLLER:set_HID_flags(touch and "touch" or "mouse")
            end
            return
        end
        if orig_mousepressed then
            return orig_mousepressed(x, y, button, touch, ...)
        end
    end

    local orig_mousereleased = love.mousereleased
    love.mousereleased = function(x, y, button, ...)
        local handled = M.on_mousereleased(x, y, button)
        if handled then
            return
        end
        if orig_mousereleased then
            return orig_mousereleased(x, y, button, ...)
        end
    end

    local orig_keypressed = love.keypressed
    love.keypressed = function(key, ...)
        local handled = M.on_keypressed(key)
        if handled then
            return
        end
        if orig_keypressed then
            return orig_keypressed(key, ...)
        end
    end

    local orig_update = love.update
    love.update = function(dt, ...)
        local ret
        if orig_update then
            ret = orig_update(dt, ...)
        end
        M.update(dt)
        return ret
    end
end

_G.HAND_BOX_SELECT = M
return M
