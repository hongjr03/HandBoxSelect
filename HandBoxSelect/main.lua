-- Optional Steamodded bridge (runs standalone with Lovely alone)
local ok, hbs = pcall(require, "hand_box_select")
if not ok or not hbs then
    return
end

if hbs.install_hooks then
    hbs.install_hooks()
end

local function is_chinese()
    local lang = G and G.SETTINGS and G.SETTINGS.language
    return lang == "zh_CN" or lang == "zh_TW"
end

local function get_labels()
    if is_chinese() then
        return {
            enabled = "启用手牌框选",
            enable_right_drag = "右键拖拽框选",
            enable_shift_left_drag = "Shift+左键框选",
            live_preview = "实时预览选中",
            show_counter = "显示计数角标",
            play_sounds = "播放滑动音效",
            suppress_hover_popup = "框选时隐藏悬浮提示",
        }
    end
    return {
        enabled = "Enable Box Select",
        enable_right_drag = "Right-Drag Box Select",
        enable_shift_left_drag = "Shift + Left-Drag Select",
        live_preview = "Live Selection Preview",
        show_counter = "Show Counter Badge",
        play_sounds = "Slide Sound Effects",
        suppress_hover_popup = "Hide Tooltips While Dragging",
    }
end

if SMODS and SMODS.current_mod then
    local mod = SMODS.current_mod
    if type(mod.config) == "table" then
        hbs.set_config(mod.config)
    else
        mod.config = hbs.config
    end

    mod.config_tab = function()
        if not (G and G.UIT and create_toggle) then
            return nil
        end
        local L = get_labels()
        return {
            n = G.UIT.ROOT,
            config = {
                align = "cm",
                padding = 0.08,
                colour = G.C.BLACK,
                r = 0.1,
                minw = 5,
            },
            nodes = {
                create_toggle({
                    label = L.enabled,
                    ref_table = hbs.config,
                    ref_value = "enabled",
                }),
                create_toggle({
                    label = L.enable_right_drag,
                    ref_table = hbs.config,
                    ref_value = "enable_right_drag",
                }),
                create_toggle({
                    label = L.enable_shift_left_drag,
                    ref_table = hbs.config,
                    ref_value = "enable_shift_left_drag",
                }),
                create_toggle({
                    label = L.live_preview,
                    ref_table = hbs.config,
                    ref_value = "live_preview",
                }),
                create_toggle({
                    label = L.show_counter,
                    ref_table = hbs.config,
                    ref_value = "show_counter",
                }),
                create_toggle({
                    label = L.play_sounds,
                    ref_table = hbs.config,
                    ref_value = "play_sounds",
                }),
                create_toggle({
                    label = L.suppress_hover_popup,
                    ref_table = hbs.config,
                    ref_value = "suppress_hover_popup",
                }),
            },
        }
    end
end
