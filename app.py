import os
import uuid
from typing import Optional

from dotenv import load_dotenv
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from supabase import Client, create_client

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "responses")
SUPABASE_TABLE = os.getenv("SUPABASE_TABLE", "voice_responses")

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    raise RuntimeError(
        "Missing Supabase credentials. Set SUPABASE_URL and SUPABASE_SERVICE_KEY."
    )

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

QUESTIONS = [
    "What is one goal you want to achieve this week?",
    "Describe your perfect vacation day.",
    "What recent challenge taught you something new?",
    "Name a book or movie that inspired you recently.",
    "If you could learn any skill instantly, what would it be?",
]

TIMER_DURATION = 30  # seconds per question


def current_user() -> Optional[dict]:
    return session.get("user")


def require_login():
    if not current_user():
        return redirect(url_for("login"))
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        if not email or not password:
            error = "Email and password are required."
        else:
            try:
                auth_response = supabase.auth.sign_in_with_password(
                    {"email": email, "password": password}
                )
                session["user"] = {
                    "id": auth_response.user.id,
                    "email": auth_response.user.email,
                    "access_token": auth_response.session.access_token,
                }
                return redirect(url_for("welcome"))
            except Exception:
                error = "Unable to sign in. Double-check your credentials."

    return render_template("login.html", error=error)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None
    success = None

    if request.method == "POST":
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not email or not password:
            error = "Email and password are required."
        elif password != confirm_password:
            error = "Passwords do not match."
        elif len(password) < 6:
            error = "Password must be at least 6 characters long."
        else:
            try:
                signup_response = supabase.auth.sign_up(
                    {"email": email, "password": password}
                )
                user = signup_response.user
                session_data = signup_response.session

                if user and session_data:
                    session["user"] = {
                        "id": user.id,
                        "email": user.email,
                        "access_token": session_data.access_token,
                    }
                    return redirect(url_for("welcome"))

                success = (
                    "Account created! Please confirm your email before signing in."
                )
            except Exception:
                error = "Unable to create account. Try a different email."

    return render_template("signup.html", error=error, success=success)


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def welcome():
    redirect_response = require_login()
    if redirect_response:
        return redirect_response

    user = current_user()
    return render_template(
        "welcome.html",
        user_email=user["email"],
        total_questions=len(QUESTIONS),
        timer_duration=TIMER_DURATION,
    )


@app.get("/interview")
def interview():
    redirect_response = require_login()
    if redirect_response:
        return redirect_response

    return render_template(
        "interview.html",
        questions=QUESTIONS,
        timer_duration=TIMER_DURATION,
    )


@app.get("/api/questions")
def get_questions():
    if not current_user():
        return jsonify({"error": "Not authenticated"}), 401

    return jsonify(
        {
            "questions": QUESTIONS,
            "total": len(QUESTIONS),
            "timer_duration": TIMER_DURATION,
        }
    )


def upload_blob(file_storage, file_label: str, user_id: str) -> Optional[str]:
    if not file_storage:
        print(f"upload_blob: No file_storage provided for {file_label}")
        return None
    
    if not hasattr(file_storage, 'filename') or not file_storage.filename:
        print(f"upload_blob: No filename for {file_label}")
        return None

    extension = os.path.splitext(file_storage.filename)[1] or ".webm"
    object_path = f"{user_id}/{file_label}-{uuid.uuid4()}{extension}"
    
    # Reset file pointer and read data
    file_storage.seek(0)
    data = file_storage.read()
    
    if not data or len(data) == 0:
        print(f"upload_blob: Empty file data for {file_label}")
        return None
    
    print(f"upload_blob: Uploading {file_label}, size: {len(data)} bytes, path: {object_path}")
    
    storage = supabase.storage.from_(SUPABASE_BUCKET)
    try:
        # Upload file
        result = storage.upload(
            object_path, 
            data, 
            file_options={"content-type": file_storage.content_type or "video/webm"}
        )
        print(f"upload_blob: Upload result for {file_label}: {result}")
        
        # Get URL - try public URL first, then signed URL for private buckets
        try:
            url = storage.get_public_url(object_path)
            print(f"upload_blob: Public URL for {file_label}: {url}")
            return url
        except:
            # If public URL fails, create signed URL (for private buckets)
            try:
                url = storage.create_signed_url(object_path, 3600)  # 1 hour expiry
                print(f"upload_blob: Signed URL for {file_label}: {url}")
                return url.get('signedURL') if isinstance(url, dict) else str(url)
            except Exception as e:
                print(f"upload_blob: Error getting URL for {file_label}: {e}")
                # Return path as fallback
                return f"{SUPABASE_URL}/storage/v1/object/{SUPABASE_BUCKET}/{object_path}"
                
    except Exception as exc:
        print(f"upload_blob: Exception uploading {file_label}: {type(exc).__name__}: {str(exc)}")
        raise RuntimeError(f"Unable to upload {file_label}: {exc}") from exc


@app.post("/api/submit-all-responses")
def submit_all_responses():
    if not current_user():
        return jsonify({"error": "Not authenticated"}), 401

    user = current_user()
    saved_responses = []
    errors = []

    try:
        # Verify storage bucket exists
        try:
            storage = supabase.storage.from_(SUPABASE_BUCKET)
            # Try to list (this will fail if bucket doesn't exist)
            storage.list(limit=1)
            print(f"Storage bucket '{SUPABASE_BUCKET}' is accessible")
        except Exception as bucket_error:
            print(f"WARNING: Storage bucket '{SUPABASE_BUCKET}' may not exist or is not accessible: {bucket_error}")
            errors.append(f"Storage bucket issue: {bucket_error}")
        
        # Debug: Log received data
        print(f"Received form data keys: {list(request.form.keys())}")
        print(f"Received files: {list(request.files.keys())}")
        
        # Check file sizes
        for key in request.files.keys():
            file = request.files[key]
            if file:
                file.seek(0, 2)  # Seek to end
                size = file.tell()
                file.seek(0)  # Reset
                print(f"File {key}: size={size} bytes, filename={getattr(file, 'filename', 'None')}, content_type={getattr(file, 'content_type', 'None')}")
        
        for idx in range(len(QUESTIONS)):
            question = request.form.get(f"question_{idx}")
            transcript = request.form.get(f"transcript_{idx}", "")
            audio_file = request.files.get(f"audio_{idx}")
            video_file = request.files.get(f"video_{idx}")

            print(f"Question {idx}: {question[:50] if question else 'None'}...")
            print(f"Transcript {idx}: {transcript[:50] if transcript else 'Empty'}...")
            print(f"Audio file {idx}: {'Present' if audio_file else 'Missing'}")
            print(f"Video file {idx}: {'Present' if video_file else 'Missing'}")

            if not question:
                errors.append(f"Question {idx + 1}: Missing question text")
                continue

            audio_url = None
            video_url = None

            try:
                if audio_file:
                    print(f"Audio file for Q{idx+1}: filename={getattr(audio_file, 'filename', 'None')}, size={len(audio_file.read()) if hasattr(audio_file, 'read') else 'unknown'}")
                    audio_file.seek(0)  # Reset file pointer
                    if hasattr(audio_file, 'filename') and audio_file.filename:
                        audio_url = upload_blob(audio_file, f"audio-q{idx+1}", user["id"])
                        print(f"Audio uploaded for Q{idx+1}: {audio_url}")
                    else:
                        print(f"Audio file for Q{idx+1} has no filename")
                else:
                    print(f"No audio file received for Q{idx+1}")
            except Exception as e:
                print(f"Audio upload error for Q{idx+1}: {type(e).__name__}: {str(e)}")
                import traceback
                traceback.print_exc()
                errors.append(f"Question {idx + 1}: Audio upload failed - {str(e)}")

            try:
                if video_file:
                    print(f"Video file for Q{idx+1}: filename={getattr(video_file, 'filename', 'None')}, size={len(video_file.read()) if hasattr(video_file, 'read') else 'unknown'}")
                    video_file.seek(0)  # Reset file pointer
                    if hasattr(video_file, 'filename') and video_file.filename:
                        video_url = upload_blob(video_file, f"video-q{idx+1}", user["id"])
                        print(f"Video uploaded for Q{idx+1}: {video_url}")
                    else:
                        print(f"Video file for Q{idx+1} has no filename")
                else:
                    print(f"No video file received for Q{idx+1}")
            except Exception as e:
                print(f"Video upload error for Q{idx+1}: {type(e).__name__}: {str(e)}")
                import traceback
                traceback.print_exc()
                errors.append(f"Question {idx + 1}: Video upload failed - {str(e)}")

            payload = {
                "user_id": user["id"],
                "question": question,
                "transcript": transcript,
                "audio_url": audio_url,
                "video_url": video_url,
            }

            try:
                result = supabase.table(SUPABASE_TABLE).insert(payload).execute()
                print(f"Database insert successful for Q{idx+1}")
                saved_responses.append(
                    {
                        "question_index": idx,
                        "question": question,
                        "audio_url": audio_url,
                        "video_url": video_url,
                    }
                )
            except Exception as e:
                error_msg = f"Question {idx + 1}: Database insert failed - {str(e)}"
                print(error_msg)
                errors.append(error_msg)

        if errors:
            return jsonify(
                {
                    "status": "partial_success",
                    "saved": saved_responses,
                    "errors": errors,
                },
                207,
            )

        return jsonify(
            {
                "status": "success",
                "message": f"All {len(QUESTIONS)} responses saved successfully",
                "saved": saved_responses,
            }
        )

    except Exception as e:
        import traceback
        print(f"Exception in submit_all_responses: {str(e)}")
        print(traceback.format_exc())
        return jsonify({"error": f"Failed to save responses: {str(e)}"}), 500


@app.route("/completion")
def completion():
    redirect_response = require_login()
    if redirect_response:
        return redirect_response

    return render_template("completion.html")


@app.get("/test-responses")
def test_responses():
    """Test route to verify responses are saved - for debugging"""
    redirect_response = require_login()
    if redirect_response:
        return redirect_response

    user = current_user()
    try:
        result = (
            supabase.table(SUPABASE_TABLE)
            .select("*")
            .eq("user_id", user["id"])
            .order("created_at", desc=True)
            .execute()
        )
        responses = result.data if result.data else []
        return jsonify(
            {
                "user_id": user["id"],
                "total_responses": len(responses),
                "responses": responses,
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/view-responses")
def view_responses():
    redirect_response = require_login()
    if redirect_response:
        return redirect_response

    user = current_user()
    
    try:
        # Fetch all responses for current user
        result = (
            supabase.table(SUPABASE_TABLE)
            .select("*")
            .eq("user_id", user["id"])
            .order("created_at", desc=False)
            .execute()
        )
        
        responses = result.data if result.data else []
        
        return render_template(
            "view_responses.html",
            responses=responses,
            user_email=user["email"],
        )
    except Exception as e:
        return render_template(
            "view_responses.html",
            responses=[],
            user_email=user["email"],
            error=f"Error loading responses: {str(e)}",
        )


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    debug = os.getenv("FLASK_ENV") == "development"
    app.run(debug=debug, host="0.0.0.0", port=port)
