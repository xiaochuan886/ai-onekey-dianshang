"""Port of build_prompt.py: category inference, creative briefs, storyboards."""

CATEGORY_MOTION = {
    "beauty": "柔和光泽掠过产品表面，液体或精华质地被微距放大，水珠与光泽流动，画面精致通透",
    "skincare": "柔和光泽掠过产品表面，液体或精华质地被微距放大，水珠与光泽流动，画面精致通透",
    "cosmetics": "妆效质感被放大，镜头快速切换产品外观与膏体细节，氛围时尚高级",
    "jewelry": "产品缓慢旋转，细碎闪光与柔焦高光营造高级感，镜头捕捉金属与宝石反射",
    "luxury": "丝绒般阴影与高级反光衬托产品，镜头节奏克制但吸睛，强调奢华仪式感",
    "food": "液体飞溅、热气或新鲜质感被近距离展示，节奏明快，更有食欲刺激",
    "drink": "冷凝水、飞溅、气泡和高能切镜增强清爽与即时购买欲",
    "electronics": "利落镜头运动、冷色高光、精密结构特写与科技感反射强化产品性能印象",
    "home": "温暖生活化场景与材质细节结合，镜头柔和推进，强调舒适和品质",
    "fashion": "镜头聚焦面料、剪裁和佩戴效果，节奏时髦，带有轻微大片感和穿搭种草气质",
}

PLATFORM_STYLE = {
    "xiaohongshu": "整体更像高转化种草短视频，精致、真实、容易激发收藏和咨询",
    "douyin": "前两秒必须更抓人，镜头切换更快，节奏更强，突出购买冲动",
    "taobao": "画面干净利落，突出产品卖点和细节质感，适合电商详情页和短视频引流",
    "tiktok": "画面节奏更国际化，强调快速吸睛、强视觉冲击和移动端传播性",
    "instagram": "更注重质感、构图和品牌感，像精致 reels 广告短片",
}

CATEGORY_STRATEGY = {
    "drink": {
        "product_role": "天然原液主角",
        "audience_fantasy": "把原产地纯净营养装进日常补给",
        "trend_language": "产地信任感、鲜果到原液、洁净质感、真实商业摄影",
        "scene_direction": "先建立产地与鲜果世界，再回到成品主体的可信赖 hero shot",
        "conversion_energy": "种草式购买冲动，强调每天都能轻松拥有",
        "segment_1_focus": "产地与原料信任",
        "segment_2_focus": "成品与日常饮用转化",
        "copy_open": "高海拔原产地，孕育更干净的原料。",
        "copy_close": "从鲜果到原液，把高原纯净带进每天。",
        "visual_keywords": "鲜果纹理、自然暖阳、竹筛、原液主体、轻微露珠、真实果园景深",
    },
    "food": {
        "product_role": "食欲型主角产品",
        "audience_fantasy": "天然好吃又放心，能马上想尝试",
        "trend_language": "质感特写、食欲刺激、真实原料、轻快镜头节奏",
        "scene_direction": "先建立真实原料，再突出成品诱人质感",
        "conversion_energy": "立刻想尝试和下单",
        "segment_1_focus": "原料与新鲜感",
        "segment_2_focus": "质感与入口想象",
        "copy_open": "看得见的新鲜原料，决定了更放心的味道。",
        "copy_close": "把真实风味装进这一口，吃得到自然满足。",
        "visual_keywords": "食材近景、纹理、蒸汽或清爽感、真实摆盘、产品主体 hero",
    },
    "beauty": {
        "product_role": "自我护理仪式感主角",
        "audience_fantasy": "用更高级的护理感完成生活升级",
        "trend_language": "精致高光、微距质感、轻奢镜头、顺滑流动",
        "scene_direction": "先建立高级质感，再回到功效和日常使用想象",
        "conversion_energy": "温和种草，强调精致生活方式",
        "segment_1_focus": "高级质感与核心成分信任",
        "segment_2_focus": "使用价值与日常拥有感",
        "copy_open": "看得见的高级质感，来自更用心的原料与配方。",
        "copy_close": "把细腻护理装进每天，让状态自然更好。",
        "visual_keywords": "高光扫过、精华流动、通透质地、极简背景、产品 hero",
    },
}

DEFAULT_STRATEGY = {
    "product_role": "产品主角",
    "audience_fantasy": "让用户产生拥有它会更好的想象",
    "trend_language": "真实高级、清晰层次、物理自然、社交媒体友好",
    "scene_direction": "先建立可信赖场景，再走向成品 hero 收尾",
    "conversion_energy": "自然种草和购买兴趣",
    "segment_1_focus": "产品来源与信任感",
    "segment_2_focus": "产品价值与拥有感",
    "copy_open": "更用心的来源，决定了更可信赖的品质。",
    "copy_close": "把它带进日常，让每一次使用都更值得。",
    "visual_keywords": "产品主体、真实材质、稳定光线、清晰主次关系",
}


def infer_category(description: str) -> str:
    text = description.lower()
    keyword_map = {
        "beauty": ["护手霜", "精华", "面霜", "口红", "香水", "护肤", "化妆", "skincare", "serum", "cream", "lipstick", "perfume", "hand cream"],
        "jewelry": ["项链", "戒指", "耳环", "珠宝", "diamond", "ring", "necklace", "jewelry"],
        "food": ["零食", "饼干", "巧克力", "食品", "snack", "cookie", "chocolate", "food"],
        "drink": ["饮料", "咖啡", "茶", "果汁", "原液", "果饮", "饮品", "刺梨", "drink", "coffee", "tea", "juice"],
        "electronics": ["耳机", "手机", "相机", "音箱", "充电", "headphone", "phone", "camera", "speaker"],
        "home": ["家居", "香薰", "杯子", "床品", "灯具", "home", "candle", "mug"],
        "fashion": ["包", "鞋", "服装", "穿搭", "bag", "shoe", "fashion", "dress"],
        "luxury": ["奢侈", "高定", "礼盒", "luxury"],
    }
    priority = ["beauty", "jewelry", "luxury", "electronics", "home", "fashion", "food", "drink"]
    for category in priority:
        keywords = keyword_map[category]
        if any(keyword in text for keyword in keywords):
            return category
    return "product"


def _category_motion(category: str) -> str:
    return CATEGORY_MOTION.get(category.lower(), "镜头围绕产品做近景和特写切换，强调材质、轮廓、光泽和购买冲动")


def _platform_style(platform: str) -> str:
    return PLATFORM_STYLE.get(platform.lower(), PLATFORM_STYLE.get(platform, "整体符合移动端社交媒体爆款短视频的吸睛节奏和转化导向"))


def _ratio_framing(ratio: str) -> str:
    if ratio == "16:9":
        return "横屏 16:9，构图更舒展，适合展示中景、环境关系和产品与场景的联动"
    return "竖屏 9:16，构图更集中，适合突出特写、近景和移动端社交媒体传播"


def _ratio_plan(ratio: str) -> dict:
    if ratio == "16:9":
        return {
            "opening_shot": "全景到中景建立镜头",
            "product_shot": "中景到近景推进",
            "hero_shot": "近景到横版 hero shot",
            "camera_style": "缓慢推进、轻微横移、稳定空间关系",
        }
    return {
        "opening_shot": "近景到中近景抓取主体",
        "product_shot": "近景到特写推进",
        "hero_shot": "近景到竖版 hero 定帧",
        "camera_style": "轻推近、轻微环绕、主体居中稳定",
    }


def _category_strategy(category: str) -> dict:
    return CATEGORY_STRATEGY.get(category.lower(), DEFAULT_STRATEGY)


def _liquid_physics(description: str, visual_keywords: str = "") -> str:
    text = f"{description} {visual_keywords}".lower()
    signals = ["杯", "液体", "原液", "果汁", "饮", "drink", "juice", "pour", "倒入", "玻璃杯", "杯子"]
    if any(s in text for s in signals):
        return (
            "如果画面出现杯子或倒液动作，必须把容器视为完整密闭实体："
            "液体只能从可见开口流出并落入容器开口内部，受重力控制；"
            "杯底、杯壁和容器外轮廓保持完整，不允许液体穿模或凭空出现。"
        )
    return ""


def build_brief(description, category, audience, platform, tone, ratio="9:16", analysis=None):
    analysis = analysis or {}
    audience_text = audience or analysis.get("audience", "") or "该产品的潜在核心消费者"
    tone_text = tone or "高级、利落、精致"
    strategy = _category_strategy(category)

    return {
        "category": category,
        "audience": audience_text,
        "tone": tone_text,
        "description": description,
        "ratio": ratio,
        "ratio_framing": _ratio_framing(ratio),
        "platform_style": _platform_style(platform),
        "motion_language": _category_motion(category),
        "selling_point": "突出最容易被短视频镜头放大的核心卖点、质感差异和使用价值",
        "emotional_hook": "让用户迅速产生想了解、收藏、咨询或购买的冲动",
        "visual_hook": "开场用高识别度产品特写、推进镜头、材质反光或使用瞬间快速抓住注意力",
        "trend_direction": "参考同类竞品爆款的节奏、构图和氛围趋势，但不模仿具体品牌和广告资产",
        "conversion_strategy": "前段抢注意力，中段强化卖点和情绪价值，结尾形成明确种草与下单想象",
        "scene_direction": analysis.get("scene_direction") or strategy["scene_direction"],
        "physics_rules": "保持主体比例、接触关系、光线方向与背景空间关系稳定，动作符合重力和材质特性",
        "product_role": strategy["product_role"],
        "audience_fantasy": strategy["audience_fantasy"],
        "trend_language": strategy["trend_language"],
        "conversion_energy": strategy["conversion_energy"],
        "segment_1_focus": strategy["segment_1_focus"],
        "segment_2_focus": strategy["segment_2_focus"],
        "copy_open": analysis.get("segment_1_copy") or strategy["copy_open"],
        "copy_close": analysis.get("segment_2_copy") or strategy["copy_close"],
        "visual_keywords": analysis.get("visual_keywords") or strategy["visual_keywords"],
        "ratio_plan": _ratio_plan(ratio),
        "liquid_physics_rules": _liquid_physics(description, strategy["visual_keywords"]),
        "has_packaging": bool(analysis.get("has_packaging", False)),
    }


def build_storyboard(brief: dict, total_duration: int = 15) -> dict:
    """Build a 6-beat storyboard for a single-storyboard-sheet workflow.

    total_duration is the full video length (Seedance 2.0 max 15s).
    Each beat gets an equal share of the timeline.
    """
    ratio_meta = brief["ratio_plan"]
    has_packaging = brief.get("has_packaging", False)
    product_anchor = "成品包装" if has_packaging else "产品主体"
    physics = brief.get("liquid_physics_rules", "") or brief["physics_rules"]

    # 6-beat narrative arc: attention → origin → material → texture → usage → hero
    arc = [
        ("purpose", brief["segment_1_focus"]),
        ("visual", brief["visual_keywords"]),
    ]
    beats = [
        {
            "beat_id": 1,
            "label": "开场抓眼",
            "purpose": f"强视觉冲击开场,快速抓住注意力,展示{product_anchor}全貌",
            "shot": ratio_meta["opening_shot"],
            "camera_move": "快速推近 slow push in",
            "visual_goal": f"{product_anchor}居中,背景干净,高识别度特写",
            "spoken_copy": brief["copy_open"],
        },
        {
            "beat_id": 2,
            "label": "产地/来源",
            "purpose": brief["segment_1_focus"],
            "shot": "中景建立镜头",
            "camera_move": "轻微横移 slow pan",
            "visual_goal": f"突出{brief['visual_keywords']},建立原料和来源的真实感",
            "spoken_copy": "",
        },
        {
            "beat_id": 3,
            "label": "材质放大",
            "purpose": "放大产品材质和工艺细节",
            "shot": "特写推进 extreme close-up",
            "camera_move": "环绕 slow orbit",
            "visual_goal": f"微距放大{brief['visual_keywords']},展示真实质感",
            "spoken_copy": "",
        },
        {
            "beat_id": 4,
            "label": "质感过渡",
            "purpose": "从原料过渡到成品,强化转化",
            "shot": ratio_meta["product_shot"],
            "camera_move": "焦点切换 rack focus",
            "visual_goal": f"{product_anchor}成为视觉焦点,层次分明",
            "spoken_copy": "",
        },
        {
            "beat_id": 5,
            "label": "使用场景",
            "purpose": brief["segment_2_focus"],
            "shot": "近景生活化场景",
            "camera_move": "手持感推进 handheld push",
            "visual_goal": f"{product_anchor}在真实使用场景中,激发拥有想象",
            "spoken_copy": "",
        },
        {
            "beat_id": 6,
            "label": "hero 收尾",
            "purpose": "形成购买冲动的最终定帧",
            "shot": ratio_meta["hero_shot"],
            "camera_move": "稳定定帧 lock-off",
            "visual_goal": f"{product_anchor}绝对视觉中心,高级感收尾",
            "spoken_copy": brief["copy_close"],
        },
    ]
    # Attach physics to every beat
    for b in beats:
        b["physics_focus"] = physics

    per_beat = round(total_duration / len(beats), 1)
    return {
        "creative_thesis": (
            f"把 {brief['product_role']} 放在最可信赖的真实场景里，"
            f"用 {brief['trend_language']} 的方式完成从吸引注意到产生购买兴趣的叙事。"
        ),
        "narrative_handoff": f"6拍叙事弧:开场抓眼→产地来源→材质放大→质感过渡→使用场景→hero收尾。",
        "total_duration": total_duration,
        "beat_count": len(beats),
        "per_beat_duration": per_beat,
        "beats": beats,
    }


def build_storyboard_prompt(brief: dict, storyboard: dict) -> str:
    """Build the prompt for generating a single multi-panel storyboard sheet.

    Output: ONE image with 6 panels in a 2x3 grid (read left-to-right,
    top-to-bottom). Style is rough pencil storyboard per the Seedance skill
    best practice — lightweight line art, not final renders.
    """
    beats = storyboard["beats"]
    has_packaging = brief.get("has_packaging", False)
    product_anchor = "产品包装" if has_packaging else "产品主体"

    panel_descs = []
    for b in beats:
        panel_descs.append(
            f"Panel {b['beat_id']} ({b['label']}): {b['shot']}, "
            f"camera {b['camera_move']}. {b['visual_goal']}."
        )
    panels_text = "\n".join(panel_descs)

    return (
        f"基于参考图中的{product_anchor}保持外观、颜色、文字完全一致，不新增任何不存在的包装结构。\n\n"
        f"Create a storyboard sheet with 6 cinematic panels arranged in a 2x3 grid layout, "
        f"clear white gutters between panels. The storyboard drawings must be black and white "
        f"only: rough pencil lines, minimal detail, fast gesture drawing energy, simple "
        f"construction and strong silhouette readability. Keep the artwork lightweight, "
        f"dynamic and unfinished like early commercial previs.\n\n"
        f"{panels_text}\n\n"
        f"Every panel must show the {product_anchor} with visible motion energy and strong "
        f"composition. Use cinematic commercial camerawork: close-ups, orbit movement, "
        f"overhead shots, push-in, focus pulls, and strong negative space.\n\n"
        f"Annotation color system:\n"
        f"red arrows = product movement\n"
        f"blue arrows = camera movement\n"
        f"green marks = framing / composition notes\n"
        f"No timestamps. End panel 6 with one overwhelming hero pose.\n\n"
        f"Keep {product_anchor} appearance identical to the reference image across all panels."
    )


def build_video_prompt(brief: dict, storyboard: dict) -> str:
    """Build the Seedance video prompt that references the storyboard sheet.

    Uses @图片1 (storyboard) and @图片2 (product) reference-image syntax.
    Seedance follows the panels left-to-right, top-to-bottom.
    """
    beats = storyboard["beats"]
    total = storyboard["total_duration"]
    has_packaging = brief.get("has_packaging", False)
    product_anchor = "产品包装" if has_packaging else "产品主体"
    physics = brief.get("liquid_physics_rules", "") or brief["physics_rules"]

    # Compact beat sequence for the prompt
    beat_seq = " → ".join([
        f"beat{b['beat_id']}({b['label']},{b['camera_move']})"
        for b in beats
    ])

    return (
        f"将分镜参考 @图片1 作为 {total} 秒视频的完整视觉与编排来源。"
        f"按从左到右、从上到下的顺序，依次遵循全部 {len(beats)} 个 beat：{beat_seq}。"
        f"不要重新诠释动作、镜头角度或情绪推进。保留分镜的镜头顺序、运动逻辑、构图变化和最终姿势。\n\n"

        f"将完整的 {len(beats)}-beat 序列压缩进 {total} 秒。每个 beat 都必须清晰呈现为快速运动快照。"
        f"使用快速剪切和转场。在最终 beat 之前不要停顿。\n\n"

        f"保持与产品参考 @图片2 中相同的 {product_anchor} 外观完全一致，"
        f"包装文字、形态、颜色不变形、不穿模、不凭空出现新结构。"
        f"{physics}\n\n"

        f"环境与风格：{brief['ratio_framing']}，{brief['platform_style']}。"
        f"电影级质感（cinematic quality），浅景深（shallow depth of field），真实商业摄影光感。\n"
        f"自然环境底音，结尾铺垫克制有质感的背景音乐。\n\n"

        f"建议旁白（克制不重复）：{beats[0]['spoken_copy']} {beats[-1]['spoken_copy']}\n"
        f"不要文字、不要注释、不要时间戳、不要水印。"
    )
