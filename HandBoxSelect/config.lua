return {
    -- 总开关 / Master toggle
    enabled = true,

    -- 右键拖拽任意位置（包括从手牌上起手）均可框选；短按右键仍保持原版取消全部选中
    enable_right_drag = true,

    -- 按住 Shift + 左键拖拽任意位置（包括从手牌上起手）均可框选，不触发拖动换位
    enable_shift_left_drag = true,

    -- 触发框选的最小拖拽距离（像素）
    drag_threshold = 8,

    -- 拖拽过程中实时预览选中效果（手牌实时抬起 + 左下角牌型预览）
    live_preview = true,

    -- 在框选矩形旁显示 当前选中数/上限 胶囊计数
    show_counter = true,

    -- 框选增减手牌时播放轻量滑动音效
    play_sounds = true,

    -- 框选拖拽时抑制卡牌悬浮提示框闪烁
    suppress_hover_popup = true,

    -- 框选矩形线条粗细与圆角半径
    box_line_width = 2.5,
    box_corner_radius = 6,

    -- 颜色配置 (RGB 0..1)
    colors = {
        add = { 0.25, 0.72, 1.0 },       -- 添加选中：天蓝
        remove = { 0.996, 0.373, 0.333 }, -- 取消选中：绯红
        replace = { 0.996, 0.78, 0.25 },  -- 替换选中 (Ctrl)：金黄
        limit = { 0.996, 0.78, 0.25 },    -- 达到选中上限提示：金黄
    },
}
