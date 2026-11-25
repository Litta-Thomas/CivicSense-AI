
import os
import time
import json
import base64
import requests
import streamlit as st
from dotenv import load_dotenv

# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")

MODEL_NAME = "gemini-3.6-flash"

API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL_NAME}:generateContent"
)

st.set_page_config(
    page_title="CivicSense AI",
    page_icon="🏙️",
    layout="centered"
)


# ==========================================
# 2. GEMINI API FUNCTION
# ==========================================

def analyze_civic_issue(description, location, image_file):

    if not API_KEY:
        raise ValueError(
            "Gemini API key not found. Check your .env file."
        )

    image_bytes = image_file.getvalue()

    image_base64 = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    mime_type = image_file.type

    prompt = f"""
You are CivicSense AI, an intelligent civic issue
detection and formal complaint generation system.

Analyse the uploaded civic issue image carefully.

USER DESCRIPTION:
{description}

ISSUE LOCATION:
{location}

YOUR TASKS:

1. Identify the civic issue visible in the image.
2. Describe the problem clearly.
3. Identify possible causes.
4. Explain the impact on public safety.
5. Classify the severity:
   Low, Medium, High or Critical.
6. Recommend suitable corrective actions.
7. Identify the appropriate authority if possible.
8. Generate a complete formal complaint.

FORMAL COMPLAINT REQUIREMENTS:

The complaint must contain:

- Recipient
- Subject
- Formal greeting
- Description of the issue
- Location
- Public inconvenience
- Safety concerns
- Requested corrective action
- Professional closing

IMPORTANT RULES:

- Use professional and formal language.
- Do not invent information.
- Use the location provided by the user.
- Do not claim uncertain details as facts.
- Make the complaint ready for review and submission.
- The complaint must be based on the uploaded image
  and the user's description.

RETURN YOUR RESPONSE AS VALID JSON ONLY.

Use this exact structure:

{{
    "issue_analysis": "Detailed civic issue analysis",
    "identified_issue": "Name of the identified issue",
    "severity": "Low, Medium, High or Critical",
    "possible_causes": "Possible causes",
    "public_impact": "Impact on the public",
    "recommended_actions": "Recommended actions",
    "formal_complaint": "Complete formal complaint letter"
}}
"""

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": API_KEY
    }

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    },
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": image_base64
                        }
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 4000,
            "responseMimeType": "application/json"
        }
    }

    # Retry temporary API errors

    for attempt in range(3):

        try:

            response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=120
            )

            if response.status_code == 200:

                result = response.json()

                candidates = result.get("candidates", [])

                if not candidates:
                    raise RuntimeError(
                        "Gemini returned no response. "
                        "The image may have been blocked or "
                        "the response may have been incomplete."
                    )

                parts = candidates[0].get(
                    "content", {}
                ).get("parts", [])

                response_text = "".join(
                    part.get("text", "")
                    for part in parts
                )

                if not response_text.strip():
                    raise RuntimeError(
                        "Gemini returned an empty response."
                    )

                # Convert Gemini JSON response into Python dictionary

                try:
                    data = json.loads(response_text)

                except json.JSONDecodeError:
                    cleaned_text = response_text.strip()

                    if cleaned_text.startswith("```"):
                        cleaned_text = cleaned_text.split(
                            "\n", 1
                        )[1].rsplit("```", 1)[0].strip()

                    data = json.loads(cleaned_text)

                required_fields = [
                    "issue_analysis",
                    "identified_issue",
                    "severity",
                    "possible_causes",
                    "public_impact",
                    "recommended_actions",
                    "formal_complaint"
                ]

                for field in required_fields:
                    if not data.get(field):
                        raise RuntimeError(
                            f"Gemini response is missing: {field}"
                        )

                return data

            # Temporary server errors

            if response.status_code in [
                429, 500, 502, 503, 504
            ]:

                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                    continue

            raise RuntimeError(
                f"Gemini API Error: {response.status_code}\n"
                f"{response.text[:1500]}"
            )

        except requests.exceptions.Timeout:

            if attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            raise RuntimeError(
                "Gemini API request timed out. "
                "Please try again."
            )

        except requests.exceptions.ConnectionError:

            if attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            raise RuntimeError(
                "Unable to connect to Gemini API. "
                "Check your internet connection."
            )

    raise RuntimeError(
        "Unable to complete the analysis after multiple attempts."
    )


# ==========================================
# 3. APPLICATION HEADER
# ==========================================

st.title("🏙️ CivicSense AI")

st.markdown(
    """
    ### AI-Powered Civic Issue Reporting System

    Report civic problems using images and AI.
    CivicSense AI analyses the issue and automatically
    generates a professional formal complaint.
    """
)

st.divider()


# ==========================================
# 4. USER INPUT SECTION
# ==========================================

st.subheader("📝 Describe the Problem")

description = st.text_area(
    "Enter your civic issue description",
    placeholder=(
        "Example: There is a large pothole "
        "near my college road."
    ),
    height=120
)

location = st.text_input(
    "📍 Enter the issue location",
    placeholder="Example: Kochi, Kerala"
)

uploaded_image = st.file_uploader(
    "📷 Upload Civic Issue Image",
    type=["jpg", "jpeg", "png", "webp"]
)


# ==========================================
# 5. IMAGE PREVIEW
# ==========================================

if uploaded_image is not None:

    st.image(
        uploaded_image,
        caption="Uploaded Civic Issue Image",
        use_container_width=True
    )


# ==========================================
# 6. ANALYZE CIVIC ISSUE BUTTON
# ==========================================

if st.button(
    "🔍 Analyze Civic Issue",
    type="primary",
    use_container_width=True
):

    if not description.strip():

        st.warning(
            "Please describe the civic issue."
        )

    elif not location.strip():

        st.warning(
            "Please enter the issue location."
        )

    elif uploaded_image is None:

        st.warning(
            "Please upload a civic issue image."
        )

    else:

        # Remove previous results when starting a new analysis

        st.session_state.pop("civic_result", None)

        with st.spinner(
            "CivicSense AI is analysing your issue "
            "and generating your formal complaint..."
        ):

            try:

                result = analyze_civic_issue(
                    description,
                    location,
                    uploaded_image
                )

                st.session_state["civic_result"] = result

                st.success(
                    "Civic issue analysis and formal complaint "
                    "generated successfully!"
                )

            except Exception as e:

                st.error(
                    f"Analysis failed: {str(e)}"
                )


# ==========================================
# 7. DISPLAY AI ANALYSIS
# ==========================================

if "civic_result" in st.session_state:

    result = st.session_state["civic_result"]

    st.divider()

    st.header("📊 Civic Issue Analysis")

    st.subheader("Identified Issue")

    st.write(result["identified_issue"])

    st.subheader("Severity Level")

    severity = result["severity"].strip().lower()

    if severity == "critical":
        st.error(result["severity"])

    elif severity == "high":
        st.warning(result["severity"])

    else:
        st.info(result["severity"])

    st.subheader("Issue Analysis")

    st.write(result["issue_analysis"])

    st.subheader("Possible Causes")

    st.write(result["possible_causes"])

    st.subheader("Public Impact")

    st.write(result["public_impact"])

    st.subheader("Recommended Actions")

    st.write(result["recommended_actions"])


# ==========================================
# 8. AUTOMATIC FORMAL COMPLAINT
# ==========================================

    st.divider()

    st.header("📄 Generated Formal Complaint")

    st.success(
        "Your formal complaint has been generated automatically!"
    )

    complaint = result["formal_complaint"]

    st.text_area(
        "Review Your Formal Complaint",
        value=complaint,
        height=450
    )


# ==========================================
# 9. DOWNLOAD COMPLAINT
# ==========================================

    st.download_button(
        label="📥 Download Formal Complaint",
        data=complaint,
        file_name="CivicSense_Formal_Complaint.txt",
        mime="text/plain",
        use_container_width=True
    )


# ==========================================
# 10. FOOTER
# ==========================================

st.divider()

st.caption(
    "CivicSense AI | Powered by Python, "
    "Streamlit and Google Gemini"
)
