"""
Transparent reasoning layer: turns the scoring engine's structured trace
into a natural-language explanation a card member or merchant can actually
read.

If ANTHROPIC_API_KEY is set, this calls Claude to write a fluent
explanation grounded strictly in the provided score breakdown (the prompt
forbids introducing new facts). If no key is set, it falls back to a
deterministic template so the demo never breaks for lack of a key — the
decision itself never depends on the LLM, only its phrasing does.
"""
import os
import json
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You are writing the explanation for an automated card-dispute decision.
You are given a structured evidence score breakdown. Write a short, plain-English
explanation (120-180 words) of the outcome for a non-technical reader.
Rules:
- Use ONLY the facts given to you. Do not invent evidence, dates, or amounts.
- Reference specific evidence items by their type (e.g. "the delivery tracking record"),
  not by internal IDs.
- State the final outcome clearly in the first sentence.
- Be neutral and factual, never apologetic or promotional.
- End with one sentence naming what would change the outcome, if relevant."""


def generate_explanation(dispute, score_result: dict) -> str:
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if gemini_key:
        try:
            return _generate_with_gemini(dispute, score_result, gemini_key)
        except Exception as exc:
            print(f"[reasoning_engine] Gemini call failed, trying fallback: {exc}")

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key:
        try:
            return _generate_with_claude(dispute, score_result, api_key)
        except Exception as exc:  # network/key issues -> fall back, never crash the demo
            print(f"[reasoning_engine] Claude call failed, using template fallback: {exc}")
    return _generate_template(dispute, score_result)


def _generate_with_gemini(dispute, score_result: dict, api_key: str) -> str:
    payload = {
        "reason_code": dispute.reason_code,
        "reason_label": score_result["reason_meta"]["label"],
        "card_member_score": score_result["card_member_score"],
        "merchant_score": score_result["merchant_score"],
        "status": score_result["status"].value if hasattr(score_result["status"], "value") else score_result["status"],
        "evidence_trace": score_result["trace"],
    }
    user_content = json.dumps(payload, default=str)

    model_setting = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").split("#")[0].strip().strip('"').strip("'")
    temp_setting = float(os.getenv("LLM_TEMPERATURE", "0.0"))

    models_to_try = [model_setting] if model_setting else []
    for m in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
        if m not in models_to_try:
            models_to_try.append(m)

    # 1. Try google.genai (official SDK)
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        for model_name in models_to_try:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_content,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=temp_setting,
                        max_output_tokens=400,
                    ),
                )
                if response.text:
                    return response.text.strip()
            except Exception:
                continue
    except Exception:
        pass

    # 2. Try google.generativeai (legacy SDK)
    try:
        import google.generativeai as ggi
        ggi.configure(api_key=api_key)
        for model_name in models_to_try:
            try:
                model = ggi.GenerativeModel(
                    model_name=model_name,
                    system_instruction=SYSTEM_PROMPT
                )
                response = model.generate_content(
                    user_content,
                    generation_config={"temperature": temp_setting}
                )
                if response.text:
                    return response.text.strip()
            except Exception:
                continue
    except Exception:
        pass

    # 3. Direct REST call via urllib (built-in standard library fallback)
    import urllib.request
    req_body = json.dumps({
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": [
            {
                "parts": [{"text": user_content}]
            }
        ],
        "generationConfig": {
            "temperature": temp_setting,
            "maxOutputTokens": 400
        }
    }).encode("utf-8")

    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=req_body,
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
        except Exception:
            continue

    raise RuntimeError("All Gemini API invocation attempts failed")



def _generate_with_claude(dispute, score_result: dict, api_key: str) -> str:

    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    payload = {
        "reason_code": dispute.reason_code,
        "reason_label": score_result["reason_meta"]["label"],
        "card_member_score": score_result["card_member_score"],
        "merchant_score": score_result["merchant_score"],
        "status": score_result["status"].value if hasattr(score_result["status"], "value") else score_result["status"],
        "evidence_trace": score_result["trace"],
    }
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": json.dumps(payload, default=str)}],
    )
    return "".join(block.text for block in message.content if block.type == "text").strip()


def _generate_template(dispute, score_result: dict) -> str:
    status = score_result["status"]
    status_val = status.value if hasattr(status, "value") else status
    cm, mc = score_result["card_member_score"], score_result["merchant_score"]

    decisive = sorted(score_result["trace"], key=lambda t: t["weighted_score"], reverse=True)
    top = decisive[:2]
    cited = " and ".join(
        f"the {t['type'].replace('_', ' ')} submitted by the {t['source'].replace('_', ' ')}"
        for t in top
    ) if top else "the evidence on file"

    outcome_line = {
        "resolved_favor_card_member": f"This dispute is resolved in favor of the card member ({cm}% vs {mc}%).",
        "resolved_favor_merchant": f"This dispute is resolved in favor of the merchant ({mc}% vs {cm}%).",
        "resolved_split": f"This dispute is resolved as a split outcome — the evidence is closely balanced ({cm}% vs {mc}%).",
        "needs_human_review": "This dispute needs human review — the automated evidence weighing did not reach a confident conclusion.",
    }.get(status_val, "This dispute has been scored.")

    return (
        f"{outcome_line} The strongest factors were {cited}, weighted by how decisive that "
        f"evidence type typically is for a \"{score_result['reason_meta']['label']}\" claim and how "
        f"verifiable it was (specific references, dates, and tracking details score higher than "
        f"general statements). "
        + (
            "A different outcome would require the losing side to submit more verifiable "
            "evidence — a tracking number, timestamped confirmation, or written policy reference."
            if status_val != "needs_human_review"
            else "More evidence from both sides — particularly delivery or communication records — "
            "would let the system reach a confident automated decision."
        )
    )
