#!/usr/bin/env python3
"""
Whisper API로 타임스탬프 추출 테스트
Gemini TTS 오디오 → Whisper → alignment.json
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def extract_alignment_whisper(audio_path: Path) -> dict:
    """
    Whisper API로 오디오에서 word-level 타임스탬프 추출
    """
    client = OpenAI(api_key=OPENAI_API_KEY)

    with open(audio_path, "rb") as audio_file:
        # timestamp_granularities로 word-level 타임스탬프 요청
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="ko",
            response_format="verbose_json",
            timestamp_granularities=["word", "segment"]
        )

    return response


def convert_to_elevenlabs_format(whisper_response) -> dict:
    """
    Whisper 응답을 ElevenLabs alignment 형식으로 변환
    (현재 파이프라인과 호환되도록)
    """
    alignment = {
        "characters": [],
        "character_start_times_seconds": [],
        "character_end_times_seconds": []
    }

    # word-level로 변환 (character-level은 Whisper가 지원 안 함)
    if hasattr(whisper_response, 'words') and whisper_response.words:
        for word in whisper_response.words:
            # 각 글자별로 시간을 균등 분배
            word_text = word.word.strip()
            word_start = word.start
            word_end = word.end
            word_duration = word_end - word_start

            if len(word_text) > 0:
                char_duration = word_duration / len(word_text)

                for i, char in enumerate(word_text):
                    char_start = word_start + (i * char_duration)
                    char_end = word_start + ((i + 1) * char_duration)

                    alignment["characters"].append(char)
                    alignment["character_start_times_seconds"].append(round(char_start, 3))
                    alignment["character_end_times_seconds"].append(round(char_end, 3))

    return alignment


def main():
    print("="*60)
    print("🧪 Whisper API 타임스탬프 추출 테스트")
    print("="*60)

    if not OPENAI_API_KEY:
        print("❌ OPENAI_API_KEY가 설정되지 않았습니다.")
        return

    print(f"✓ API 키 확인됨: {OPENAI_API_KEY[:20]}...")

    # Gemini TTS로 생성한 오디오 파일
    audio_path = Path(__file__).parent.parent.parent / "output" / "_test_gemini" / "test_gemini_tts.wav"

    if not audio_path.exists():
        print(f"❌ 오디오 파일이 없습니다: {audio_path}")
        return

    print(f"\n📁 오디오 파일: {audio_path}")
    print(f"   크기: {audio_path.stat().st_size:,} bytes")

    # Whisper API 호출
    print("\n🔄 Whisper API 호출 중...")
    response = extract_alignment_whisper(audio_path)

    print("\n✓ API 호출 성공!")

    # 응답 분석
    print("\n" + "="*50)
    print("📋 Whisper 응답 분석")
    print("="*50)

    print(f"\n전체 텍스트: {response.text}")
    print(f"언어: {response.language}")
    print(f"길이: {response.duration:.2f}초")

    # Segments 출력
    if hasattr(response, 'segments') and response.segments:
        print(f"\n📍 Segments ({len(response.segments)}개):")
        for seg in response.segments:
            print(f"  [{seg.start:.2f}s - {seg.end:.2f}s] {seg.text}")

    # Words 출력
    if hasattr(response, 'words') and response.words:
        print(f"\n📍 Words ({len(response.words)}개):")
        for word in response.words[:20]:  # 처음 20개만
            print(f"  [{word.start:.3f}s - {word.end:.3f}s] '{word.word}'")
        if len(response.words) > 20:
            print(f"  ... 외 {len(response.words) - 20}개")

    # ElevenLabs 형식으로 변환
    print("\n" + "="*50)
    print("🔄 ElevenLabs alignment 형식으로 변환")
    print("="*50)

    alignment = convert_to_elevenlabs_format(response)

    print(f"\n글자 수: {len(alignment['characters'])}개")
    print(f"샘플 (처음 10글자):")
    for i in range(min(10, len(alignment['characters']))):
        char = alignment['characters'][i]
        start = alignment['character_start_times_seconds'][i]
        end = alignment['character_end_times_seconds'][i]
        print(f"  '{char}': {start:.3f}s - {end:.3f}s")

    # 저장
    output_dir = audio_path.parent
    alignment_path = output_dir / "alignment_whisper.json"
    with open(alignment_path, "w", encoding="utf-8") as f:
        json.dump(alignment, f, ensure_ascii=False, indent=2)
    print(f"\n✓ Alignment 저장: {alignment_path}")

    # 원본 Whisper 응답도 저장
    whisper_path = output_dir / "whisper_response.json"
    whisper_data = {
        "text": response.text,
        "language": response.language,
        "duration": response.duration,
        "segments": [{"start": s.start, "end": s.end, "text": s.text} for s in (response.segments or [])],
        "words": [{"start": w.start, "end": w.end, "word": w.word} for w in (response.words or [])]
    }
    with open(whisper_path, "w", encoding="utf-8") as f:
        json.dump(whisper_data, f, ensure_ascii=False, indent=2)
    print(f"✓ Whisper 원본 응답 저장: {whisper_path}")

    # 비용 계산
    print("\n" + "="*50)
    print("💰 비용")
    print("="*50)
    duration_min = response.duration / 60
    cost = duration_min * 0.006
    print(f"오디오 길이: {response.duration:.2f}초 ({duration_min:.3f}분)")
    print(f"Whisper API 비용: ${cost:.4f} ($0.006/분)")


if __name__ == "__main__":
    main()
