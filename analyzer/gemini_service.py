import json
import re
import google.generativeai as genai
from django.conf import settings


def build_prompt(review_text: str) -> str:
    return f"""You are a forensic linguistic expert specializing in deception detection for local businesses in Nepal.
Your task is to analyze the following review for authenticity.

Review Text: "{review_text}"

Analyze the text based on these psychological and contextual markers:
1. Lack of Specificity: Does the review mention specific items (e.g., "the buff momo was spicy") or just generic praise (e.g., "best food ever")?
2. Pronoun Usage: Fake reviews often avoid first-person pronouns ("I", "we") to distance the writer from the lie, or over-use them to over-compensate.
3. Emotional Extremity: Is it 100% positive or 100% negative without any "middle-ground" nuances typical of real human experiences?
4. Language Nuance: If in Nepali or Romanized Nepali, does it sound like a local's natural flow, or a translated/marketing script?
5. Sensory Details: Genuine reviews often mention smells, sounds, or specific interactions with staff.
6. Review should be not ai generated.
7. Review will be in romanized nepali or english or pure nepali.
8. Review should be long enough to be a review.

Return ONLY a valid JSON object with no extra text, no markdown, no code blocks:
{{
  "isFake": boolean,
  "confidenceScore": 0.0 to 1.0,
  "detectedMarkers": ["list", "of", "red-flags"],
  "reason": "Explain your psychological reasoning in one clear sentence."
}}"""


def _parse_gemini_response(raw_text: str) -> dict:
    """Parse and validate the raw text from Gemini into the expected dict."""
    raw_text = raw_text.strip()


    raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
    raw_text = re.sub(r"\s*```$", "", raw_text)

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Gemini returned non-JSON response: {raw_text[:300]}") from e

    
    required_keys = {"isFake", "confidenceScore", "detectedMarkers", "reason"}
    if not required_keys.issubset(result.keys()):
        missing = required_keys - result.keys()
        raise ValueError(f"Gemini response missing keys: {missing}")

    return result


async def analyze_review_async(review_text: str) -> dict:
    """
    Async version — calls Gemini's async API so the Django worker is
    never blocked waiting for the network response.

    Raises ValueError  — Gemini returned unparseable / incomplete JSON.
    Raises RuntimeError — API key missing or Gemini-level error.
    """
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured in environment variables.")

    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-2.5-flash")

    prompt = build_prompt(review_text)

    response = await model.generate_content_async(
        prompt,
        generation_config=genai.GenerationConfig(
            temperature=0.2,
            max_output_tokens=512,
        ),
    )

    return _parse_gemini_response(response.text)
