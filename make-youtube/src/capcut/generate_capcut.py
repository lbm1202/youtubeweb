#!/usr/bin/env python3
"""
CapCut 프로젝트 생성기
파이프라인 결과물 (MP3, SRT, 이미지)을 CapCut 프로젝트로 자동 변환
"""

import json
import uuid
import os
import re
import shutil
from pathlib import Path
from datetime import datetime
import subprocess
from PIL import Image


def generate_uuid():
    """CapCut 형식의 UUID 생성"""
    return str(uuid.uuid4()).upper()


def parse_srt_time(time_str):
    """SRT 시간을 마이크로초로 변환"""
    # 00:00:00,000 형식
    match = re.match(r'(\d{2}):(\d{2}):(\d{2}),(\d{3})', time_str)
    if match:
        h, m, s, ms = map(int, match.groups())
        return (h * 3600 + m * 60 + s) * 1000000 + ms * 1000
    return 0


def parse_srt(srt_path):
    """SRT 파일 파싱"""
    subtitles = []
    with open(srt_path, 'r', encoding='utf-8') as f:
        content = f.read()

    blocks = content.strip().split('\n\n')
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            time_line = lines[1]
            text = ' '.join(lines[2:])

            times = time_line.split(' --> ')
            if len(times) == 2:
                start = parse_srt_time(times[0].strip())
                end = parse_srt_time(times[1].strip())
                subtitles.append({
                    'start': start,
                    'duration': end - start,
                    'text': text
                })

    return subtitles


def get_audio_duration_us(audio_path):
    """오디오 파일의 길이를 마이크로초로 반환"""
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
             '-of', 'csv=p=0', audio_path],
            capture_output=True, text=True
        )
        duration_sec = float(result.stdout.strip())
        return int(duration_sec * 1000000)
    except:
        return 0


def create_text_material(subtitle, group_id):
    """자막용 텍스트 material 생성"""
    material_id = generate_uuid()

    # content JSON 구조 (획 포함)
    content = {
        "styles": [{
            "fill": {
                "alpha": 1.0,
                "content": {
                    "render_type": "solid",
                    "solid": {"alpha": 1.0, "color": [1.0, 1.0, 1.0]}
                }
            },
            "font": {
                "id": "",
                "path": "/Applications/CapCut.app/Contents/Resources/Font/SystemFont/en.ttf"
            },
            "range": [0, len(subtitle['text'])],
            "size": 5.0,
            "strokes": [{
                "width": 0.08,
                "mode": 0,
                "content": {
                    "render_type": "solid",
                    "solid": {"color": [0.0, 0.0, 0.0]}
                }
            }]
        }],
        "text": subtitle['text']
    }

    return {
        "recognize_task_id": "",
        "id": material_id,
        "name": "",
        "recognize_text": "",
        "recognize_model": "",
        "punc_model": "",
        "type": "subtitle",
        "content": json.dumps(content, ensure_ascii=False),
        "base_content": "",
        "words": {"start_time": [], "end_time": [], "text": []},
        "current_words": {"start_time": [], "end_time": [], "text": []},
        "global_alpha": 1.0,
        "background_color": "#ffa880",
        "background_alpha": 0.6,
        "background_style": 1,
        "combo_info": {"text_templates": []},
        "caption_template_info": {
            "resource_id": "", "third_resource_id": "", "resource_name": "",
            "category_id": "", "category_name": "", "effect_id": "",
            "request_id": "", "path": "", "is_new": False, "source_platform": 0
        },
        "layer_weight": 1,
        "letter_spacing": 0.0,
        "text_curve": None,
        "text_loop_on_path": False,
        "offset_on_path": 0.0,
        "enable_path_typesetting": False,
        "text_exceeds_path_process_type": 0,
        "text_typesetting_paths": None,
        "text_typesetting_paths_file": "",
        "text_typesetting_path_index": 0,
        "line_spacing": 0.02,
        "has_shadow": False,
        "shadow_color": "",
        "shadow_alpha": 0.9,
        "shadow_smoothing": 0.45,
        "shadow_distance": 5.0,
        "shadow_point": {"x": 0.636, "y": -0.636},
        "shadow_angle": -45.0,
        "border_alpha": 1.0,
        "border_color": "#000000",
        "border_width": 0.08,
        "border_mode": 0,
        "style_name": "",
        "text_color": "#FFFFFF",
        "text_alpha": 1.0,
        "font_name": "",
        "font_title": "none",
        "font_size": 5.0,
        "font_path": "/Applications/CapCut.app/Contents/Resources/Font/SystemFont/en.ttf",
        "font_id": "",
        "font_resource_id": "",
        "initial_scale": 1.0,
        "font_url": "",
        "typesetting": 0,
        "alignment": 1,
        "line_feed": 1,
        "use_effect_default_color": True,
        "is_rich_text": False,
        "shape_clip_x": False,
        "shape_clip_y": False,
        "ktv_color": "",
        "text_to_audio_ids": [],
        "bold_width": 0.0,
        "italic_degree": 0,
        "underline": False,
        "underline_width": 0.05,
        "underline_offset": 0.22,
        "sub_type": 0,
        "check_flag": 31,
        "text_size": 30,
        "font_category_name": "",
        "font_source_platform": 0,
        "font_third_resource_id": "",
        "font_category_id": "",
        "add_type": 2,
        "operation_type": 0,
        "recognize_type": 0,
        "fonts": [],
        "background_round_radius": 0.0,
        "background_width": 0.0,
        "background_height": 0.0,
        "background_vertical_offset": 0.0,
        "background_horizontal_offset": 0.0,
        "background_fill": "",
        "font_team_id": "",
        "tts_auto_update": False,
        "text_preset_resource_id": "",
        "group_id": group_id,
        "preset_id": "",
        "preset_name": "",
        "preset_category": "",
        "preset_category_id": "",
        "preset_index": 0,
        "preset_has_set_alignment": False,
        "force_apply_line_max_width": False,
        "language": "",
        "relevance_segment": [],
        "original_size": [],
        "fixed_width": -1.0,
        "fixed_height": -1.0,
        "line_max_width": 0.82,
        "oneline_cutoff": False,
        "cutoff_postfix": "",
        "subtitle_template_original_fontsize": 0.0,
        "subtitle_keywords": None,
        "inner_padding": -1.0,
        "multi_language_current": "none",
        "source_from": "",
        "is_lyric_effect": False,
        "lyric_group_id": "",
        "lyrics_template": {
            "resource_id": "", "resource_name": "", "panel": "",
            "effect_id": "", "path": "", "category_id": "",
            "category_name": "", "request_id": ""
        },
        "is_batch_replace": False,
        "is_words_linear": False,
        "ssml_content": "",
        "subtitle_keywords_config": None,
        "sub_template_id": -1,
        "translate_original_text": ""
    }


def create_audio_material(audio_path, duration_us):
    """오디오 material 생성"""
    material_id = generate_uuid()

    return {
        "id": material_id,
        "type": "extract_music",
        "name": os.path.basename(audio_path),
        "duration": duration_us,
        "path": str(Path(audio_path).absolute()),
        "category_name": "local",
        "wave_points": [],
        "music_id": generate_uuid(),
        "app_id": 0,
        "text_id": "",
        "tone_type": "",
        "source_platform": 0,
        "video_id": "",
        "effect_id": "",
        "resource_id": "",
        "third_resource_id": "",
        "category_id": "",
        "intensifies_path": "",
        "formula_id": "",
        "check_flag": 1,
        "team_id": "",
        "local_material_id": generate_uuid(),
        "tone_speaker": "",
        "mock_tone_speaker": "",
        "tone_effect_id": "",
        "tone_effect_name": "",
        "tone_platform": "",
        "cloned_model_type": "",
        "tone_category_id": "",
        "tone_category_name": "",
        "tone_second_category_id": "",
        "tone_second_category_name": "",
        "tone_emotion_name_key": "",
        "tone_emotion_style": "",
        "tone_emotion_role": "",
        "tone_emotion_selection": "",
        "tone_emotion_scale": 0.0,
        "moyin_emotion": "",
        "request_id": "",
        "query": "",
        "search_id": "",
        "sound_separate_type": "",
        "is_text_edit_overdub": False,
        "is_ugc": False,
        "is_ai_clone_tone": False,
        "is_ai_clone_tone_post": False,
        "source_from": "",
        "copyright_limit_type": "none",
        "aigc_history_id": "",
        "aigc_item_id": "",
        "music_source": "",
        "pgc_id": "",
        "pgc_name": "",
        "similiar_music_info": {"original_song_id": "", "original_song_name": ""},
        "ai_music_type": 0,
        "ai_music_enter_from": "",
        "lyric_type": 0,
        "tts_task_id": "",
        "tts_generate_scene": "",
        "ai_music_generate_scene": 0
    }


def create_video_material(image_path, duration_us):
    """이미지/비디오 material 생성"""
    material_id = generate_uuid()
    abs_path = str(Path(image_path).absolute())

    # 실제 이미지 크기 읽기
    try:
        with Image.open(image_path) as img:
            img_width, img_height = img.size
    except Exception:
        img_width, img_height = 1024, 1024

    return {
        "id": material_id,
        "type": "photo",
        "name": os.path.basename(image_path),
        "path": abs_path,
        "duration": 10800000000,
        "width": img_width,
        "height": img_height,
        "category_name": "",
        "category_id": "",
        "check_flag": 62978047,
        "crop": {
            "lower_left_x": 0.0, "lower_left_y": 1.0,
            "lower_right_x": 1.0, "lower_right_y": 1.0,
            "upper_left_x": 0.0, "upper_left_y": 0.0,
            "upper_right_x": 1.0, "upper_right_y": 0.0
        },
        "crop_ratio": "free",
        "crop_scale": 1.0,
        "extra_type_option": 0,
        "formula_id": "",
        "freeze": None,
        "has_audio": False,
        "height": img_height,
        "width": img_width,
        "intensifies_audio_path": "",
        "intensifies_path": "",
        "is_ai_generate_content": False,
        "is_copyright": False,
        "is_text_edit_overdub": False,
        "is_unified_beauty_mode": False,
        "local_id": "",
        "local_material_id": "",
        "material_id": "",
        "material_name": os.path.basename(image_path),
        "material_url": "",
        "matting": {"flag": 0, "has_use_quick_brush": False, "has_use_quick_eraser": False, "interactiveTime": [], "path": "", "strokes": []},
        "media_path": "",
        "object_locked": None,
        "origin_material_id": "",
        "request_id": "",
        "reverse_intensifies_path": "",
        "reverse_path": "",
        "smart_motion": None,
        "source": 0,
        "source_platform": 0,
        "stable": {"matrix_path": "", "stable_level": 0, "time_range": {"duration": 0, "start": 0}},
        "team_id": "",
        "video_algorithm": {"algorithms": [], "deflicker": None, "motion_blur_config": None, "noise_reduction": None, "path": "", "quality_enhance": None, "time_range": None},
        "aigc_type": "none"
    }


def create_text_segment(subtitle, material_id, render_index):
    """텍스트 segment 생성"""
    segment_id = generate_uuid()
    animation_id = generate_uuid()

    return {
        "id": segment_id,
        "source_timerange": None,
        "target_timerange": {
            "start": subtitle['start'],
            "duration": subtitle['duration']
        },
        "render_timerange": {"start": 0, "duration": 0},
        "desc": "",
        "state": 0,
        "speed": 1.0,
        "is_loop": False,
        "is_tone_modify": False,
        "reverse": False,
        "intensifies_audio": False,
        "cartoon": False,
        "volume": 1.0,
        "last_nonzero_volume": 1.0,
        "clip": {
            "scale": {"x": 1.0, "y": 1.0},
            "rotation": 0.0,
            "transform": {"x": 0.0, "y": -0.8},
            "flip": {"vertical": False, "horizontal": False},
            "alpha": 1.0
        },
        "uniform_scale": {"on": True, "value": 1.0},
        "material_id": material_id,
        "extra_material_refs": [animation_id],
        "render_index": render_index,
        "keyframe_refs": [],
        "enable_lut": False,
        "enable_adjust": False,
        "enable_hsl": False,
        "visible": True,
        "group_id": "",
        "enable_color_curves": True,
        "enable_hsl_curves": True,
        "track_render_index": 1,
        "hdr_settings": None,
        "enable_color_wheels": True,
        "track_attribute": 0,
        "is_placeholder": False,
        "template_id": "",
        "enable_smart_color_adjust": False,
        "template_scene": "default",
        "common_keyframes": [],
        "caption_info": None,
        "responsive_layout": {
            "enable": False, "target_follow": "",
            "size_layout": 0, "horizontal_pos_layout": 0, "vertical_pos_layout": 0
        },
        "enable_color_match_adjust": False,
        "enable_color_correct_adjust": False,
        "enable_adjust_mask": False,
        "raw_segment_id": "",
        "lyric_keyframes": None,
        "enable_video_mask": True,
        "digital_human_template_group_id": "",
        "color_correct_alg_result": "",
        "source": "segmentsourcenormal",
        "enable_mask_stroke": False,
        "enable_mask_shadow": False
    }, animation_id


def create_audio_segment(material_id, duration_us):
    """오디오 segment 생성"""
    segment_id = generate_uuid()
    speed_id = generate_uuid()
    mapping_id = generate_uuid()

    return {
        "id": segment_id,
        "source_timerange": {"start": 0, "duration": duration_us},
        "target_timerange": {"start": 0, "duration": duration_us},
        "render_timerange": {"start": 0, "duration": 0},
        "desc": "",
        "state": 0,
        "speed": 1.0,
        "is_loop": False,
        "is_tone_modify": False,
        "reverse": False,
        "intensifies_audio": False,
        "cartoon": False,
        "volume": 1.0,
        "last_nonzero_volume": 1.0,
        "clip": None,
        "uniform_scale": None,
        "material_id": material_id,
        "extra_material_refs": [speed_id, mapping_id],
        "render_index": 0,
        "keyframe_refs": [],
        "enable_lut": False,
        "enable_adjust": False,
        "enable_hsl": False,
        "visible": True,
        "group_id": "",
        "enable_color_curves": True,
        "enable_hsl_curves": True,
        "track_render_index": 2,
        "hdr_settings": None,
        "enable_color_wheels": True,
        "track_attribute": 0,
        "is_placeholder": False,
        "template_id": "",
        "enable_smart_color_adjust": False,
        "template_scene": "default",
        "common_keyframes": [],
        "caption_info": None,
        "responsive_layout": {
            "enable": False, "target_follow": "",
            "size_layout": 0, "horizontal_pos_layout": 0, "vertical_pos_layout": 0
        },
        "enable_color_match_adjust": False,
        "enable_color_correct_adjust": False,
        "enable_adjust_mask": False,
        "raw_segment_id": "",
        "lyric_keyframes": None,
        "enable_video_mask": True,
        "digital_human_template_group_id": "",
        "color_correct_alg_result": "",
        "source": "segmentsourcenormal",
        "enable_mask_stroke": False,
        "enable_mask_shadow": False
    }, speed_id, mapping_id


def create_video_extra_materials():
    """비디오 segment에 필요한 extra materials 생성"""
    speed_id = generate_uuid()
    placeholder_id = generate_uuid()
    canvas_id = generate_uuid()
    channel_id = generate_uuid()
    color_id = generate_uuid()
    vocal_id = generate_uuid()

    materials = {
        "speed": {
            "id": speed_id,
            "type": "speed",
            "mode": 0,
            "speed": 1.0,
            "curve_speed": None
        },
        "placeholder_info": {
            "id": placeholder_id,
            "type": "placeholder_info",
            "meta_type": "none",
            "res_path": "",
            "res_text": "",
            "error_path": "",
            "error_text": ""
        },
        "canvas": {
            "id": canvas_id,
            "type": "canvas_color",
            "color": "",
            "blur": 0.0,
            "image": "",
            "album_image": "",
            "image_id": "",
            "image_name": "",
            "source_platform": 0,
            "team_id": ""
        },
        "sound_channel_mapping": {
            "id": channel_id,
            "type": "",
            "audio_channel_mapping": 0,
            "is_config_open": False
        },
        "material_color": {
            "id": color_id,
            "is_color_clip": False,
            "is_gradient": False,
            "solid_color": "",
            "gradient_colors": [],
            "gradient_percents": [],
            "gradient_angle": 90.0,
            "width": 0.0,
            "height": 0.0
        },
        "vocal_separation": {
            "id": vocal_id,
            "type": "vocal_separation",
            "choice": 0,
            "removed_sounds": [],
            "time_range": None,
            "production_path": "",
            "final_algorithm": "",
            "enter_from": ""
        }
    }

    refs = [speed_id, placeholder_id, canvas_id, channel_id, color_id, vocal_id]
    return materials, refs


def create_ken_burns_keyframes(duration_us, scene_index):
    """Ken Burns 효과 키프레임 생성 (4방향 순환 + 줌인)"""
    # 4방향 패턴 정의 (시작 → 끝)
    # 좌상→우하, 우상→좌하, 좌하→우상, 우하→좌상
    patterns = [
        {"start_x": -0.03, "start_y": -0.03, "end_x": 0.03, "end_y": 0.03},   # 좌상→우하
        {"start_x": 0.03, "start_y": -0.03, "end_x": -0.03, "end_y": 0.03},   # 우상→좌하
        {"start_x": -0.03, "start_y": 0.03, "end_x": 0.03, "end_y": -0.03},   # 좌하→우상
        {"start_x": 0.03, "start_y": 0.03, "end_x": -0.03, "end_y": -0.03},   # 우하→좌상
    ]

    pattern = patterns[scene_index % 4]

    # 줌 설정: 1.0 → 1.15
    start_scale = 1.0
    end_scale = 1.15

    # 끝 시간 (약간 여유)
    end_time = int(duration_us * 0.99)

    def create_keyframe(time_offset, value):
        return {
            "id": generate_uuid(),
            "curveType": "Line",
            "time_offset": time_offset,
            "left_control": {"x": 0.0, "y": 0.0},
            "right_control": {"x": 0.0, "y": 0.0},
            "values": [value],
            "string_value": "",
            "graphID": ""
        }

    keyframes = [
        {
            "id": generate_uuid(),
            "material_id": "",
            "property_type": "KFTypePositionX",
            "keyframe_list": [
                create_keyframe(0, pattern["start_x"]),
                create_keyframe(end_time, pattern["end_x"])
            ]
        },
        {
            "id": generate_uuid(),
            "material_id": "",
            "property_type": "KFTypePositionY",
            "keyframe_list": [
                create_keyframe(0, pattern["start_y"]),
                create_keyframe(end_time, pattern["end_y"])
            ]
        },
        {
            "id": generate_uuid(),
            "material_id": "",
            "property_type": "KFTypeScaleX",
            "keyframe_list": [
                create_keyframe(0, start_scale),
                create_keyframe(end_time, end_scale)
            ]
        }
    ]

    return keyframes


def create_video_segment(material_id, start_us, duration_us, render_index, extra_refs, scene_index=0):
    """비디오/이미지 segment 생성 (Ken Burns 효과 포함)"""
    segment_id = generate_uuid()

    # Ken Burns 키프레임 생성
    keyframes = create_ken_burns_keyframes(duration_us, scene_index)

    # 시작 위치로 clip 설정
    patterns = [
        {"start_x": -0.03, "start_y": -0.03},
        {"start_x": 0.03, "start_y": -0.03},
        {"start_x": -0.03, "start_y": 0.03},
        {"start_x": 0.03, "start_y": 0.03},
    ]
    pattern = patterns[scene_index % 4]

    return {
        "id": segment_id,
        "source_timerange": {"start": 0, "duration": duration_us},
        "target_timerange": {"start": start_us, "duration": duration_us},
        "render_timerange": {"start": 0, "duration": 0},
        "desc": "",
        "state": 0,
        "speed": 1.0,
        "is_loop": False,
        "is_tone_modify": False,
        "reverse": False,
        "intensifies_audio": False,
        "cartoon": False,
        "volume": 1.0,
        "last_nonzero_volume": 1.0,
        "clip": {
            "scale": {"x": 1.0, "y": 1.0},
            "rotation": 0.0,
            "transform": {"x": pattern["start_x"], "y": pattern["start_y"]},
            "flip": {"vertical": False, "horizontal": False},
            "alpha": 1.0
        },
        "uniform_scale": {"on": True, "value": 1.0},
        "material_id": material_id,
        "extra_material_refs": extra_refs,
        "render_index": render_index,
        "keyframe_refs": [],
        "enable_lut": True,
        "enable_adjust": True,
        "enable_hsl": False,
        "visible": True,
        "group_id": "",
        "enable_color_curves": True,
        "enable_hsl_curves": True,
        "track_render_index": 0,
        "hdr_settings": {"mode": 1, "intensity": 1.0, "nits": 1000},
        "enable_color_wheels": True,
        "track_attribute": 0,
        "is_placeholder": False,
        "template_id": "",
        "enable_smart_color_adjust": False,
        "template_scene": "default",
        "common_keyframes": keyframes,
        "caption_info": None,
        "responsive_layout": {
            "enable": False, "target_follow": "",
            "size_layout": 0, "horizontal_pos_layout": 0, "vertical_pos_layout": 0
        },
        "enable_color_match_adjust": False,
        "enable_color_correct_adjust": False,
        "enable_adjust_mask": False,
        "raw_segment_id": "",
        "lyric_keyframes": None,
        "enable_video_mask": True,
        "digital_human_template_group_id": "",
        "color_correct_alg_result": "",
        "source": "segmentsourcenormal",
        "enable_mask_stroke": False,
        "enable_mask_shadow": False
    }


def create_material_animation(animation_id):
    """텍스트 애니메이션 material 생성"""
    return {
        "id": animation_id,
        "type": "sticker_animation",
        "name": "",
        "animations": [],
        "multi_language_current": "none"
    }


def create_speed_material(speed_id):
    """속도 material 생성"""
    return {
        "id": speed_id,
        "type": "speed",
        "name": "",
        "mode": 0,
        "speed": 1.0,
        "curve_speed": None
    }


def create_sound_channel_mapping(mapping_id):
    """사운드 채널 매핑 생성"""
    return {
        "id": mapping_id,
        "type": "none",
        "audio_channel_mapping": 0
    }


def generate_capcut_project(output_dir, project_name=None):
    """CapCut 프로젝트 생성"""
    output_dir = Path(output_dir)

    # 필요한 파일 찾기
    srt_file = output_dir / "subtitle.srt"
    audio_file = output_dir / "audio.mp3"
    images_dir = output_dir / "images"
    storyboard_file = output_dir / "_intermediate" / "storyboard.json"

    if not srt_file.exists():
        print(f"SRT 파일을 찾을 수 없습니다: {srt_file}")
        return None

    if not audio_file.exists():
        print(f"오디오 파일을 찾을 수 없습니다: {audio_file}")
        return None

    # SRT 파싱
    subtitles = parse_srt(srt_file)
    print(f"자막 {len(subtitles)}개 로드")

    # 오디오 길이
    audio_duration = get_audio_duration_us(str(audio_file))
    print(f"오디오 길이: {audio_duration / 1000000:.2f}초")

    # 스토리보드에서 이미지 정보 로드
    scenes = []
    if storyboard_file.exists():
        with open(storyboard_file, 'r', encoding='utf-8') as f:
            storyboard = json.load(f)
            scenes = storyboard.get('scenes', [])
        print(f"스토리보드 씬 {len(scenes)}개 로드")

    # Materials 생성
    text_materials = []
    audio_materials = []
    video_materials = []
    material_animations = []
    speeds = []
    sound_channel_mappings = []

    # 텍스트 segments
    text_segments = []
    group_id = f"import_{int(datetime.now().timestamp() * 1000)}"

    for i, subtitle in enumerate(subtitles):
        material = create_text_material(subtitle, group_id)
        text_materials.append(material)

        segment, animation_id = create_text_segment(subtitle, material['id'], 14000 + i)
        text_segments.append(segment)

        animation = create_material_animation(animation_id)
        material_animations.append(animation)

    # 오디오 material과 segment
    audio_material = create_audio_material(str(audio_file), audio_duration)
    audio_materials.append(audio_material)

    audio_segment, speed_id, mapping_id = create_audio_segment(audio_material['id'], audio_duration)

    speed = create_speed_material(speed_id)
    speeds.append(speed)

    mapping = create_sound_channel_mapping(mapping_id)
    sound_channel_mappings.append(mapping)

    # 비디오/이미지 segments
    video_segments = []
    canvases = []
    placeholder_infos = []
    material_colors = []
    vocal_separations = []

    if scenes and images_dir.exists():
        for i, scene in enumerate(scenes):
            raw_image_path = scene.get('image_path', f'images/scene_{i+1:03d}.png')
            # ../images/ -> images/ (storyboard.json이 _intermediate/에 있어서 ../가 붙음)
            if raw_image_path.startswith('../'):
                raw_image_path = raw_image_path[3:]
            image_path = output_dir / raw_image_path
            if image_path.exists():
                # 씬 시간 계산 (SRT 형식에서 변환)
                start_str = scene.get('start', '00:00:00,000')
                end_str = scene.get('end', '00:00:05,000')
                start_us = parse_srt_time(start_str)
                end_us = parse_srt_time(end_str)
                duration_us = end_us - start_us

                material = create_video_material(str(image_path), duration_us)
                video_materials.append(material)

                # extra materials 생성
                extra_mats, extra_refs = create_video_extra_materials()
                speeds.append(extra_mats["speed"])
                placeholder_infos.append(extra_mats["placeholder_info"])
                canvases.append(extra_mats["canvas"])
                sound_channel_mappings.append(extra_mats["sound_channel_mapping"])
                material_colors.append(extra_mats["material_color"])
                vocal_separations.append(extra_mats["vocal_separation"])

                segment = create_video_segment(material['id'], start_us, duration_us, i, extra_refs, scene_index=i)
                video_segments.append(segment)

    # 트랙 구성
    tracks = [
        {
            "id": generate_uuid(),
            "type": "video",
            "segments": video_segments,
            "flag": 0,
            "attribute": 0,
            "name": "",
            "is_default_name": True
        },
        {
            "id": generate_uuid(),
            "type": "text",
            "segments": text_segments,
            "flag": 0,
            "attribute": 0,
            "name": "",
            "is_default_name": True
        },
        {
            "id": generate_uuid(),
            "type": "audio",
            "segments": [audio_segment],
            "flag": 0,
            "attribute": 0,
            "name": "",
            "is_default_name": True
        }
    ]

    # 전체 프로젝트 구조
    project = {
        "id": generate_uuid(),
        "version": 360000,
        "new_version": "155.0.0",
        "name": project_name or "",
        "duration": audio_duration,
        "create_time": 0,
        "update_time": 0,
        "fps": 30.0,
        "is_drop_frame_timecode": False,
        "color_space": -1,
        "config": {
            "video_mute": False,
            "record_audio_last_index": 1,
            "extract_audio_last_index": 1,
            "original_sound_last_index": 1,
            "subtitle_recognition_id": "",
            "subtitle_taskinfo": [],
            "lyrics_recognition_id": "",
            "lyrics_taskinfo": [],
            "subtitle_sync": True,
            "lyrics_sync": True,
            "sticker_max_index": 1,
            "adjust_max_index": 1,
            "material_save_mode": 0,
            "export_range": None,
            "maintrack_adsorb": True,
            "combination_max_index": 1,
            "attachment_info": [],
            "zoom_info_params": None,
            "system_font_list": [],
            "multi_language_mode": "none",
            "multi_language_main": "none",
            "multi_language_current": "none",
            "multi_language_list": [],
            "subtitle_keywords_config": None,
            "use_float_render": False
        },
        "canvas_config": {
            "ratio": "original",
            "width": 1920,
            "height": 1080,
            "background": None
        },
        "tracks": tracks,
        "group_container": None,
        "materials": {
            "flowers": [],
            "videos": video_materials,
            "tail_leaders": [],
            "audios": audio_materials,
            "images": [],
            "texts": text_materials,
            "effects": [],
            "stickers": [],
            "canvases": canvases,
            "transitions": [],
            "audio_effects": [],
            "audio_fades": [],
            "beats": [],
            "material_animations": material_animations,
            "placeholders": [],
            "placeholder_infos": placeholder_infos,
            "speeds": speeds,
            "common_mask": [],
            "chromas": [],
            "text_templates": [],
            "realtime_denoises": [],
            "audio_pannings": [],
            "audio_pitch_shifts": [],
            "video_trackings": [],
            "hsl": [],
            "drafts": [],
            "color_curves": [],
            "hsl_curves": [],
            "primary_color_wheels": [],
            "log_color_wheels": [],
            "video_effects": [],
            "audio_balances": [],
            "handwrites": [],
            "manual_deformations": [],
            "manual_beautys": [],
            "plugin_effects": [],
            "sound_channel_mappings": sound_channel_mappings,
            "green_screens": [],
            "shapes": [],
            "material_colors": material_colors,
            "digital_humans": [],
            "digital_human_model_dressing": [],
            "smart_crops": [],
            "ai_translates": [],
            "audio_track_indexes": [],
            "loudnesses": [],
            "vocal_beautifys": [],
            "vocal_separations": vocal_separations,
            "smart_relights": [],
            "time_marks": [],
            "multi_language_refs": [],
            "video_shadows": [],
            "video_strokes": [],
            "video_radius": []
        },
        "keyframes": {
            "videos": [],
            "audios": [],
            "texts": [],
            "stickers": [],
            "filters": [],
            "adjusts": [],
            "handwrites": [],
            "effects": []
        },
        "keyframe_graph_list": [],
        "platform": {
            "os": "mac",
            "os_version": "14.4.1",
            "app_id": 359289,
            "app_version": "7.9.0",
            "app_source": "cc",
            "device_id": "generated",
            "hard_disk_id": "generated",
            "mac_address": "generated"
        },
        "last_modified_platform": {
            "os": "mac",
            "os_version": "14.4.1",
            "app_id": 359289,
            "app_version": "7.9.0",
            "app_source": "cc",
            "device_id": "generated",
            "hard_disk_id": "generated",
            "mac_address": "generated"
        },
        "mutable_config": None,
        "cover": None,
        "retouch_cover": None,
        "extra_info": None,
        "relationships": [],
        "render_index_track_mode_on": True,
        "free_render_index_mode_on": False,
        "static_cover_image_path": "",
        "source": "default",
        "time_marks": None,
        "path": "",
        "lyrics_effects": [],
        "uneven_animation_template_info": {
            "composition": "",
            "content": "",
            "order": "",
            "sub_template_info_list": []
        },
        "draft_type": "video",
        "smart_ads_info": {
            "page_from": "",
            "routine": "",
            "draft_url": ""
        },
        "function_assistant_info": {
            "smart_rec_applied": False,
            "fixed_rec_applied": False,
            "auto_adjust": False,
            "auto_adjust_segid_list": [],
            "color_correction": False,
            "color_correction_segid_list": [],
            "enhance_quality": False,
            "smooth_slow_motion": False,
            "deflicker_segid_list": [],
            "video_noise_segid_list": [],
            "enhance_quality_segid_list": [],
            "smart_segid_list": [],
            "retouch": False,
            "retouch_segid_list": [],
            "enhande_voice": False,
            "enhance_voice_segid_list": [],
            "audio_noise_segid_list": [],
            "auto_caption": False,
            "auto_caption_segid_list": [],
            "auto_caption_template_id": "",
            "caption_opt": False,
            "caption_opt_segid_list": [],
            "eye_correction": False,
            "eye_correction_segid_list": [],
            "normalize_loudness": False,
            "normalize_loudness_segid_list": [],
            "normalize_loudness_audio_denoise_segid_list": [],
            "auto_adjust_fixed": False,
            "auto_adjust_fixed_value": 50.0,
            "color_correction_fixed": False,
            "color_correction_fixed_value": 50.0,
            "normalize_loudness_fixed": False,
            "enhande_voice_fixed": False,
            "retouch_fixed": False,
            "enhance_quality_fixed": False,
            "smooth_slow_motion_fixed": False,
            "fps": {"num": 0, "den": 1}
        }
    }

    return project


def _build_draft_materials_value(project, audio_path, now_us):
    """draft_meta_info의 draft_materials value 구성"""
    now_ts = int(datetime.now().timestamp())
    materials = []

    # "none" 플레이스홀더 (CapCut 기본 첫 번째 항목)
    materials.append({
        "ai_group_type": "",
        "create_time": now_ts,
        "duration": 33333,
        "extra_info": "",
        "file_Path": "",
        "height": 0,
        "id": generate_uuid().lower(),
        "import_time": now_ts,
        "import_time_ms": now_us,
        "item_source": 1,
        "md5": "",
        "metetype": "none",
        "roughcut_time_range": {"duration": 33333, "start": 0},
        "sub_time_range": {"duration": -1, "start": -1},
        "type": 0,
        "width": 0
    })

    # 이미지 추가
    for video in project.get('materials', {}).get('videos', []):
        path = video.get('path', '')
        if path:
            materials.append({
                "ai_group_type": "",
                "create_time": now_ts,
                "duration": 5000000,
                "extra_info": os.path.basename(path),
                "file_Path": path,
                "height": video.get('height', 1024),
                "id": generate_uuid().lower(),
                "import_time": now_ts,
                "import_time_ms": now_us,
                "item_source": 1,
                "md5": "",
                "metetype": "photo",
                "roughcut_time_range": {"duration": -1, "start": -1},
                "sub_time_range": {"duration": -1, "start": -1},
                "type": 0,
                "width": video.get('width', 1024)
            })

    # 오디오 추가
    for audio in project.get('materials', {}).get('audios', []):
        path = audio.get('path', '')
        if path:
            materials.append({
                "ai_group_type": "",
                "create_time": int(datetime.now().timestamp()),
                "duration": audio.get('duration', 0),
                "extra_info": os.path.basename(path),
                "file_Path": path,
                "height": 0,
                "id": generate_uuid().lower(),
                "import_time": int(datetime.now().timestamp()),
                "import_time_ms": now_us,
                "item_source": 1,
                "md5": "",
                "metetype": "music",
                "roughcut_time_range": {"duration": audio.get('duration', 0), "start": 0},
                "sub_time_range": {"duration": -1, "start": -1},
                "type": 0,
                "width": 0
            })

    return materials


def save_to_capcut(project, project_name, audio_path):
    """CapCut 프로젝트 폴더에 저장 (파일 복사 방식)"""
    capcut_dir = Path.home() / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"

    if not capcut_dir.exists():
        print(f"CapCut 프로젝트 폴더를 찾을 수 없습니다: {capcut_dir}")
        return None

    # 프로젝트 폴더 생성
    project_dir = capcut_dir / project_name
    project_dir.mkdir(exist_ok=True)

    # 필요한 하위 폴더 생성
    resources_dir = project_dir / "Resources"
    for subdir in ['Resources', 'adjust_mask', 'matting', 'qr_upload', 'smart_crop', 'subdraft', 'common_attachment']:
        (project_dir / subdir).mkdir(exist_ok=True)

    # 오디오 파일 복사 및 경로 업데이트
    audio_src = Path(audio_path)
    audio_dst = resources_dir / audio_src.name
    if audio_src.exists():
        shutil.copy2(audio_src, audio_dst)
        print(f"오디오 복사: {audio_dst.name}")

    for audio in project.get('materials', {}).get('audios', []):
        if audio.get('path'):
            audio['path'] = str(audio_dst)

    # 이미지 파일 복사 및 경로 업데이트
    for video in project.get('materials', {}).get('videos', []):
        if video.get('path'):
            img_src = Path(video['path'])
            img_dst = resources_dir / img_src.name
            if img_src.exists() and not img_dst.exists():
                shutil.copy2(img_src, img_dst)
            video['path'] = str(img_dst)
    print(f"이미지 {len(project.get('materials', {}).get('videos', []))}개 복사")

    # draft_info.json 저장
    draft_path = project_dir / "draft_info.json"
    with open(draft_path, 'w', encoding='utf-8') as f:
        json.dump(project, f, ensure_ascii=False)

    # draft_meta_info.json 생성
    now_us = int(datetime.now().timestamp() * 1000000)
    draft_id = project['id']
    duration = project['duration']

    draft_meta = {
        "cloud_draft_cover": True,
        "cloud_draft_sync": True,
        "cloud_package_completed_time": "",
        "draft_cloud_capcut_purchase_info": "",
        "draft_cloud_last_action_download": False,
        "draft_cloud_package_type": "",
        "draft_cloud_purchase_info": "",
        "draft_cloud_template_id": "",
        "draft_cloud_tutorial_info": "",
        "draft_cloud_videocut_purchase_info": "",
        "draft_cover": "draft_cover.jpg",
        "draft_deeplink_url": "",
        "draft_enterprise_info": {
            "draft_enterprise_extra": "",
            "draft_enterprise_id": "",
            "draft_enterprise_name": "",
            "enterprise_material": []
        },
        "draft_fold_path": str(project_dir),
        "draft_id": draft_id,
        "draft_is_ae_produce": False,
        "draft_is_ai_packaging_used": False,
        "draft_is_ai_shorts": False,
        "draft_is_ai_translate": False,
        "draft_is_article_video_draft": False,
        "draft_is_cloud_temp_draft": False,
        "draft_is_from_deeplink": "false",
        "draft_is_invisible": False,
        "draft_is_web_article_video": False,
        "draft_materials": [
            {
                "type": 0,
                "value": _build_draft_materials_value(project, audio_path, now_us)
            },
            {"type": 1, "value": []},
            {"type": 2, "value": []},
            {"type": 3, "value": []},
            {"type": 6, "value": []},
            {"type": 7, "value": []},
            {"type": 8, "value": []}
        ],
        "draft_materials_copied_info": [],
        "draft_name": project_name,
        "draft_need_rename_folder": False,
        "draft_new_version": "",
        "draft_removable_storage_device": "",
        "draft_root_path": str(capcut_dir),
        "draft_segment_extra_info": [],
        "draft_timeline_materials_size_": 0,
        "draft_type": "",
        "draft_web_article_video_enter_from": "",
        "tm_draft_cloud_completed": "",
        "tm_draft_cloud_entry_id": -1,
        "tm_draft_cloud_modified": 0,
        "tm_draft_cloud_parent_entry_id": -1,
        "tm_draft_cloud_space_id": -1,
        "tm_draft_cloud_user_id": -1,
        "tm_draft_create": now_us,
        "tm_draft_modified": now_us,
        "tm_draft_removed": 0,
        "tm_duration": duration
    }

    with open(project_dir / "draft_meta_info.json", 'w', encoding='utf-8') as f:
        json.dump(draft_meta, f, ensure_ascii=False)

    # 기타 필요한 파일들
    with open(project_dir / "draft_agency_config.json", 'w') as f:
        json.dump({"create_draft_time": int(datetime.now().timestamp()), "draft_enterprise_extra": "", "draft_enterprise_id": "", "draft_enterprise_name": ""}, f)

    with open(project_dir / "draft_biz_config.json", 'w') as f:
        f.write("")

    with open(project_dir / "draft_virtual_store.json", 'w') as f:
        json.dump({"draft_virtual_materials": [], "effect_virtual_materials": [], "flower_virtual_materials": []}, f)

    with open(project_dir / "draft_settings", 'w') as f:
        json.dump({"draft_settings_version": 1, "graphic_optimization_enable": True}, f)

    with open(project_dir / "performance_opt_info.json", 'w') as f:
        json.dump({"decode_opt": True, "enable_track_opt": False, "opt_applied": False}, f)

    # root_meta_info.json 업데이트
    root_meta_path = capcut_dir / "root_meta_info.json"
    if root_meta_path.exists():
        with open(root_meta_path, 'r', encoding='utf-8') as f:
            root_meta = json.load(f)
    else:
        root_meta = {"all_draft_store": [], "draft_ids": 0, "root_path": str(capcut_dir)}

    # 기존 항목 제거 (같은 이름이 있으면)
    root_meta["all_draft_store"] = [d for d in root_meta["all_draft_store"] if d.get("draft_name") != project_name]

    # 새 항목 추가
    new_entry = {
        "cloud_draft_cover": True,
        "cloud_draft_sync": True,
        "draft_cloud_last_action_download": False,
        "draft_cloud_purchase_info": "",
        "draft_cloud_template_id": "",
        "draft_cloud_tutorial_info": "",
        "draft_cloud_videocut_purchase_info": "",
        "draft_cover": str(project_dir / "draft_cover.jpg"),
        "draft_fold_path": str(project_dir),
        "draft_id": draft_id,
        "draft_is_ai_shorts": False,
        "draft_is_cloud_temp_draft": False,
        "draft_is_invisible": False,
        "draft_is_web_article_video": False,
        "draft_json_file": str(draft_path),
        "draft_name": project_name,
        "draft_new_version": "",
        "draft_root_path": str(capcut_dir),
        "draft_timeline_materials_size": 0,
        "draft_type": "",
        "draft_web_article_video_enter_from": "",
        "streaming_edit_draft_ready": True,
        "tm_draft_cloud_completed": "",
        "tm_draft_cloud_entry_id": -1,
        "tm_draft_cloud_modified": 0,
        "tm_draft_cloud_parent_entry_id": -1,
        "tm_draft_cloud_space_id": -1,
        "tm_draft_cloud_user_id": -1,
        "tm_draft_create": now_us,
        "tm_draft_modified": now_us,
        "tm_draft_removed": 0,
        "tm_duration": duration
    }

    root_meta["all_draft_store"].insert(0, new_entry)
    root_meta["draft_ids"] = root_meta.get("draft_ids", 0) + 1

    with open(root_meta_path, 'w', encoding='utf-8') as f:
        json.dump(root_meta, f, ensure_ascii=False)

    print(f"CapCut 프로젝트 저장됨: {project_dir}")
    print(f"root_meta_info.json 업데이트됨")
    return project_dir


def save_as_zip(project, project_name, audio_path, output_dir):
    """CapCut 프로젝트를 ZIP으로 생성"""
    import tempfile
    import zipfile

    output_dir = Path(output_dir)

    with tempfile.TemporaryDirectory() as tmp_dir:
        project_dir = Path(tmp_dir) / project_name
        project_dir.mkdir()

        # 하위 폴더 생성
        resources_dir = project_dir / "Resources"
        for subdir in ['Resources', 'adjust_mask', 'matting', 'qr_upload',
                        'smart_crop', 'subdraft', 'common_attachment']:
            (project_dir / subdir).mkdir(exist_ok=True)

        # 오디오 파일 복사 및 경로를 상대 경로로 설정
        audio_src = Path(audio_path)
        audio_dst = resources_dir / audio_src.name
        if audio_src.exists():
            shutil.copy2(audio_src, audio_dst)
            print(f"오디오 복사: {audio_dst.name}")

        for audio_mat in project.get('materials', {}).get('audios', []):
            if audio_mat.get('path'):
                audio_mat['path'] = f"Resources/{audio_src.name}"

        # 이미지 파일 복사 및 경로를 상대 경로로 설정
        for video_mat in project.get('materials', {}).get('videos', []):
            if video_mat.get('path'):
                img_src = Path(video_mat['path'])
                img_dst = resources_dir / img_src.name
                if img_src.exists() and not img_dst.exists():
                    shutil.copy2(img_src, img_dst)
                video_mat['path'] = f"Resources/{img_src.name}"
        print(f"이미지 {len(project.get('materials', {}).get('videos', []))}개 복사")

        # draft_info.json 저장
        with open(project_dir / "draft_info.json", 'w', encoding='utf-8') as f:
            json.dump(project, f, ensure_ascii=False)

        # draft_meta_info.json 생성
        now_us = int(datetime.now().timestamp() * 1000000)
        draft_meta = {
            "cloud_draft_cover": True,
            "cloud_draft_sync": True,
            "draft_cover": "draft_cover.jpg",
            "draft_fold_path": "",
            "draft_id": project['id'],
            "draft_is_invisible": False,
            "draft_materials": [
                {"type": 0, "value": _build_draft_materials_value(project, audio_path, now_us)},
                {"type": 1, "value": []},
                {"type": 2, "value": []},
                {"type": 3, "value": []},
                {"type": 6, "value": []},
                {"type": 7, "value": []},
                {"type": 8, "value": []}
            ],
            "draft_materials_copied_info": [],
            "draft_name": project_name,
            "tm_draft_create": now_us,
            "tm_draft_modified": now_us,
            "tm_draft_removed": 0,
            "tm_duration": project['duration']
        }
        with open(project_dir / "draft_meta_info.json", 'w', encoding='utf-8') as f:
            json.dump(draft_meta, f, ensure_ascii=False)

        # 기타 필요한 파일들
        with open(project_dir / "draft_agency_config.json", 'w') as f:
            json.dump({
                "create_draft_time": int(datetime.now().timestamp()),
                "draft_enterprise_extra": "",
                "draft_enterprise_id": "",
                "draft_enterprise_name": ""
            }, f)
        with open(project_dir / "draft_biz_config.json", 'w') as f:
            f.write("")
        with open(project_dir / "draft_virtual_store.json", 'w') as f:
            json.dump({
                "draft_virtual_materials": [],
                "effect_virtual_materials": [],
                "flower_virtual_materials": []
            }, f)
        with open(project_dir / "draft_settings", 'w') as f:
            json.dump({"draft_settings_version": 1, "graphic_optimization_enable": True}, f)
        with open(project_dir / "performance_opt_info.json", 'w') as f:
            json.dump({"decode_opt": True, "enable_track_opt": False, "opt_applied": False}, f)

        # ZIP 생성
        zip_path = output_dir / "capcut_project.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for file in project_dir.rglob('*'):
                if file.is_file():
                    arcname = str(file.relative_to(Path(tmp_dir)))
                    zf.write(file, arcname)

        print(f"CapCut ZIP 생성됨: {zip_path}")
        return zip_path


def main():
    import argparse

    parser = argparse.ArgumentParser(description='파이프라인 결과물을 CapCut 프로젝트로 변환')
    parser.add_argument('output_dir', help='파이프라인 출력 디렉토리')
    parser.add_argument('--name', '-n', help='프로젝트 이름', default=None)
    parser.add_argument('--save-local', '-l', action='store_true', help='로컬에 JSON만 저장')
    parser.add_argument('--zip', '-z', action='store_true', help='ZIP 파일로 생성')

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        print(f"출력 디렉토리를 찾을 수 없습니다: {output_dir}")
        return

    # 프로젝트 이름 결정
    project_name = args.name or output_dir.name

    # 프로젝트 생성
    project = generate_capcut_project(output_dir, project_name)

    if project is None:
        return

    # 오디오 파일 경로
    audio_file = output_dir / "audio.mp3"

    if args.zip:
        # ZIP 파일로 생성
        save_as_zip(project, project_name, str(audio_file), output_dir)
    elif args.save_local:
        # 로컬에 JSON 저장
        local_path = output_dir / "capcut_project.json"
        with open(local_path, 'w', encoding='utf-8') as f:
            json.dump(project, f, ensure_ascii=False, indent=2)
        print(f"로컬에 저장됨: {local_path}")
    else:
        # CapCut 폴더에 저장 (외부 경로 참조 방식)
        save_to_capcut(project, project_name, str(audio_file))


if __name__ == "__main__":
    main()
