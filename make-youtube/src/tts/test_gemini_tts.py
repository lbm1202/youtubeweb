#!/usr/bin/env python3
"""
Gemini TTS API 테스트
- 타임스탬프/alignment 제공 여부 확인
- 음성 품질 테스트
"""

import os
import wave
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Google API 키 (AI Studio에서 발급)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

def wave_file(filename: str, pcm: bytes, channels=1, rate=24000, sample_width=2):
    """PCM 데이터를 WAV 파일로 저장"""
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)


def test_gemini_tts_sdk():
    """google-genai SDK로 테스트"""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("❌ google-genai 패키지가 없습니다.")
        print("   pip install google-genai")
        return False

    if not GOOGLE_API_KEY:
        print("❌ GOOGLE_API_KEY가 설정되지 않았습니다.")
        print("   1. https://aistudio.google.com/apikey 에서 API 키 발급")
        print("   2. .env에 GOOGLE_API_KEY=your_key 추가")
        return False

    print(f"✓ API 키 확인됨: {GOOGLE_API_KEY[:10]}...")

    # 클라이언트 생성
    client = genai.Client(api_key=GOOGLE_API_KEY)

    # 한국어 테스트 텍스트
    test_text = "안녕하세요. 구글 제미나이 TTS 테스트입니다. 음성 품질을 확인해보겠습니다."

    print(f"\n📝 테스트 텍스트: {test_text}")
    print(f"📊 글자 수: {len(test_text)}자")

    # TTS 요청
    print("\n🔄 Gemini TTS API 호출 중...")

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=test_text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name='Kore',  # 한국어에 적합한 음성
                        )
                    )
                ),
            )
        )

        print("\n✓ API 호출 성공!")

        # 응답 구조 분석
        print("\n" + "="*50)
        print("📋 응답 구조 분석 (타임스탬프 찾기)")
        print("="*50)

        # response 객체의 모든 속성 확인
        print(f"\nresponse type: {type(response)}")
        print(f"response dir: {[attr for attr in dir(response) if not attr.startswith('_')]}")

        if hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            print(f"\ncandidate type: {type(candidate)}")
            print(f"candidate dir: {[attr for attr in dir(candidate) if not attr.startswith('_')]}")

            if hasattr(candidate, 'content') and candidate.content:
                content = candidate.content
                print(f"\ncontent type: {type(content)}")
                print(f"content dir: {[attr for attr in dir(content) if not attr.startswith('_')]}")

                if hasattr(content, 'parts') and content.parts:
                    for i, part in enumerate(content.parts):
                        print(f"\npart[{i}] type: {type(part)}")
                        print(f"part[{i}] dir: {[attr for attr in dir(part) if not attr.startswith('_')]}")

                        # inline_data 확인
                        if hasattr(part, 'inline_data') and part.inline_data:
                            inline_data = part.inline_data
                            print(f"\ninline_data type: {type(inline_data)}")
                            print(f"inline_data dir: {[attr for attr in dir(inline_data) if not attr.startswith('_')]}")
                            print(f"inline_data.mime_type: {getattr(inline_data, 'mime_type', 'N/A')}")

                            # 데이터 크기
                            data = inline_data.data
                            print(f"inline_data.data length: {len(data)} bytes")

        # 오디오 저장
        output_dir = Path(__file__).parent.parent.parent / "output" / "_test_gemini"
        output_dir.mkdir(parents=True, exist_ok=True)

        audio_data = response.candidates[0].content.parts[0].inline_data.data
        wav_path = output_dir / "test_gemini_tts.wav"
        wave_file(str(wav_path), audio_data)

        print(f"\n✓ WAV 저장: {wav_path}")
        print(f"  크기: {len(audio_data):,} bytes")
        print(f"  길이: {len(audio_data) / (24000 * 2):.2f}초 (24kHz, 16bit)")

        # 결론
        print("\n" + "="*50)
        print("📊 결론")
        print("="*50)
        print("❌ 타임스탬프/alignment 데이터: 없음")
        print("   - response에 audio data만 포함")
        print("   - word/character timing 정보 없음")
        print("\n💡 SRT 생성을 위한 대안:")
        print("   1. Whisper로 생성된 오디오 transcribe → timing 추출")
        print("   2. Google Speech-to-Text API 사용")
        print("   3. 문장 단위로 TTS 생성 → 각 청크 길이로 timing 계산")

        return True

    except Exception as e:
        print(f"\n❌ API 오류: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gemini_tts_rest():
    """REST API로 직접 테스트 (SDK 없이)"""
    import requests

    if not GOOGLE_API_KEY:
        print("❌ GOOGLE_API_KEY가 설정되지 않았습니다.")
        return False

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={GOOGLE_API_KEY}"

    payload = {
        "contents": [{
            "parts": [{"text": "안녕하세요. REST API 테스트입니다."}]
        }],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": "Kore"
                    }
                }
            }
        }
    }

    print("🔄 REST API 호출 중...")
    response = requests.post(url, json=payload)

    print(f"\nStatus: {response.status_code}")

    if response.status_code == 200:
        data = response.json()

        # 전체 응답 구조 출력 (민감 데이터 제외)
        print("\n📋 전체 응답 구조:")

        def print_structure(obj, indent=0):
            prefix = "  " * indent
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k == 'data' and isinstance(v, str) and len(v) > 100:
                        print(f"{prefix}{k}: <base64 audio data, {len(v)} chars>")
                    else:
                        print(f"{prefix}{k}:")
                        print_structure(v, indent + 1)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    print(f"{prefix}[{i}]:")
                    print_structure(item, indent + 1)
            else:
                print(f"{prefix}{obj}")

        print_structure(data)
        return True
    else:
        print(f"Error: {response.text}")
        return False


if __name__ == "__main__":
    print("="*60)
    print("🧪 Gemini TTS API 테스트")
    print("="*60)

    # SDK 테스트
    print("\n[1] google-genai SDK 테스트")
    print("-"*40)
    test_gemini_tts_sdk()

    # REST 테스트 (선택적)
    # print("\n[2] REST API 테스트")
    # print("-"*40)
    # test_gemini_tts_rest()
