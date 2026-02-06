#!/usr/bin/env python3
"""
CapCut 프로젝트 생성기 (Portable 버전)
output 폴더에 프로젝트 저장 + ZIP 압축
"""

import json
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

# 기존 모듈에서 함수들 import
from generate_capcut import (
    generate_uuid,
    parse_srt,
    get_audio_duration_us,
    create_text_material,
    create_audio_material,
    create_video_material,
    create_text_segment,
    create_audio_segment,
    create_video_segment,
    create_material_animation,
    create_speed_material,
    create_sound_channel_mapping,
    create_video_extra_materials,
    parse_srt_time,
)


def generate_capcut_project_portable(output_dir, project_name=None):
    """CapCut 프로젝트 생성 (portable 버전 - 상대 경로 사용)"""
    output_dir = Path(output_dir)

    # 필요한 파일 찾기
    srt_file = output_dir / "subtitle.srt"
    audio_file = output_dir / "audio.mp3"
    images_dir = output_dir / "images"
    storyboard_file = output_dir / "_intermediate" / "storyboard.json"

    if not srt_file.exists():
        print(f"SRT 파일을 찾을 수 없습니다: {srt_file}")
        return None, []

    if not audio_file.exists():
        print(f"오디오 파일을 찾을 수 없습니다: {audio_file}")
        return None, []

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

    # 복사할 파일 목록 (src, dst_relative)
    files_to_copy = []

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

    # 오디오 material과 segment (상대 경로 사용)
    audio_rel_path = f"Resources/{audio_file.name}"
    audio_material = create_audio_material(str(audio_file), audio_duration)
    audio_material['path'] = audio_rel_path  # 상대 경로로 덮어쓰기
    audio_materials.append(audio_material)
    files_to_copy.append((str(audio_file), audio_rel_path))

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

                # 상대 경로
                image_rel_path = f"Resources/{image_path.name}"

                material = create_video_material(str(image_path), duration_us)
                material['path'] = image_rel_path  # 상대 경로로 덮어쓰기
                video_materials.append(material)
                files_to_copy.append((str(image_path), image_rel_path))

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

    return project, files_to_copy


def save_portable(project, project_name, output_dir, files_to_copy):
    """Portable CapCut 프로젝트 저장 + ZIP 압축"""
    output_dir = Path(output_dir)

    # 프로젝트 폴더 생성
    project_dir = output_dir / "capcut_project"
    if project_dir.exists():
        shutil.rmtree(project_dir)
    project_dir.mkdir(parents=True)

    # 필요한 하위 폴더 생성
    resources_dir = project_dir / "Resources"
    for subdir in ['Resources', 'adjust_mask', 'matting', 'qr_upload', 'smart_crop', 'subdraft', 'common_attachment']:
        (project_dir / subdir).mkdir(exist_ok=True)

    # 파일 복사
    for src, dst_rel in files_to_copy:
        dst = project_dir / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if Path(src).exists():
            shutil.copy2(src, dst)

    print(f"파일 {len(files_to_copy)}개 복사 완료")

    # draft_info.json 저장
    draft_path = project_dir / "draft_info.json"
    with open(draft_path, 'w', encoding='utf-8') as f:
        json.dump(project, f, ensure_ascii=False)

    # draft_meta_info.json 생성
    now_us = int(datetime.now().timestamp() * 1000000)
    draft_id = project['id']
    duration = project['duration']

    # draft_materials 구성
    draft_materials_value = []
    for video in project.get('materials', {}).get('videos', []):
        path = video.get('path', '')
        if path:
            draft_materials_value.append({
                "ai_group_type": "",
                "create_time": -1,
                "duration": video.get('duration', 5000000),
                "extra_info": Path(path).name,
                "file_Path": path,
                "height": video.get('height', 1024),
                "id": generate_uuid().lower(),
                "import_time": -1,
                "import_time_ms": -1,
                "item_source": 1,
                "md5": "",
                "metetype": "photo",
                "roughcut_time_range": {"duration": -1, "start": -1},
                "sub_time_range": {"duration": -1, "start": -1},
                "type": 0,
                "width": video.get('width', 1024)
            })

    for audio in project.get('materials', {}).get('audios', []):
        path = audio.get('path', '')
        if path:
            draft_materials_value.append({
                "ai_group_type": "",
                "create_time": int(datetime.now().timestamp()),
                "duration": audio.get('duration', 0),
                "extra_info": Path(path).name,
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
        "draft_fold_path": "",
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
            {"type": 0, "value": draft_materials_value},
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
        "draft_root_path": "",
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

    print(f"프로젝트 폴더 생성: {project_dir}")

    # ZIP 압축 (프로젝트 폴더를 포함하여 com.lveditor.draft에 바로 풀 수 있도록)
    zip_path = output_dir / f"{project_name}.capcut.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in project_dir.rglob('*'):
            if file_path.is_file():
                arcname = Path(project_name) / file_path.relative_to(project_dir)
                zf.write(file_path, str(arcname))

    print(f"ZIP 압축 완료: {zip_path}")
    print(f"ZIP 크기: {zip_path.stat().st_size / 1024 / 1024:.1f}MB")

    return zip_path


def main():
    import argparse

    parser = argparse.ArgumentParser(description='파이프라인 결과물을 Portable CapCut 프로젝트로 변환')
    parser.add_argument('output_dir', help='파이프라인 출력 디렉토리')
    parser.add_argument('--name', '-n', help='프로젝트 이름', default=None)
    parser.add_argument('--no-zip', action='store_true', help='ZIP 압축 생략')

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        print(f"출력 디렉토리를 찾을 수 없습니다: {output_dir}")
        return

    # 프로젝트 이름 결정
    project_name = args.name or output_dir.name

    # 프로젝트 생성
    project, files_to_copy = generate_capcut_project_portable(output_dir, project_name)

    if project is None:
        return

    # Portable 저장
    zip_path = save_portable(project, project_name, output_dir, files_to_copy)

    if args.no_zip and zip_path and zip_path.exists():
        zip_path.unlink()
        print("ZIP 파일 삭제됨 (--no-zip 옵션)")


if __name__ == "__main__":
    main()
