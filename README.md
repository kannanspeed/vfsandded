# Voice-to-Text Interview Application

A Flask-based interview application that records video/audio responses with speech-to-text transcription and stores everything in Supabase.

## Features

- User authentication (Sign up/Sign in)
- Automated interview flow with 5 questions
- 30-second timer per question
- Video and audio recording
- Speech-to-text transcription
- Manual navigation (Next/Previous buttons)
- Data persistence in Supabase (Database + Storage)

## Tech Stack

- **Backend:** Flask (Python)
- **Database:** Supabase (PostgreSQL)
- **Storage:** Supabase Storage
- **Frontend:** HTML, CSS, JavaScript
- **Speech Recognition:** Web Speech API

## Setup

### Prerequisites

- Python 3.8+
- Supabase account
- Git

### Local Development

1. **Clone the repository:**
   ```bash
   git clone https://github.com/kannanspeed/vfsandded.git
   cd vfsandded
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Mac/Linux
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file:
   ```env
   FLASK_SECRET_KEY=your-secret-key-here
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_SERVICE_KEY=your-service-role-key
   SUPABASE_BUCKET=responses
   SUPABASE_TABLE=voice_responses
   ```

5. **Set up Supabase:**
   - Run the SQL script in Supabase Dashboard: `supabase_setup.sql`
   - Create storage bucket named `responses` (private)

6. **Run the application:**
   ```bash
   python app.py
   ```

7. **Access the app:**
   Open `http://localhost:5001` in your browser

## Deployment on Render

### Step 1: Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/kannanspeed/vfsandded.git
git push -u origin main
```

### Step 2: Deploy on Render

1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click "New +" → "Web Service"
3. Connect your GitHub repository: `kannanspeed/vfsandded`
4. Configure:
   - **Name:** voice-to-text-interview
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Add Environment Variables:
   - `FLASK_SECRET_KEY` - Generate a strong secret key
   - `SUPABASE_URL` - Your Supabase project URL
   - `SUPABASE_SERVICE_KEY` - Your Supabase service role key
   - `SUPABASE_BUCKET` - `responses`
   - `SUPABASE_TABLE` - `voice_responses`
6. Click "Create Web Service"

### Step 3: Update Supabase Settings

After deployment, update your Supabase:
- Add Render URL to allowed origins (if using CORS)
- Verify storage bucket exists and has correct policies

## Project Structure

```
.
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── Procfile              # Process file for Render
├── render.yaml           # Render configuration
├── .gitignore            # Git ignore file
├── supabase_setup.sql    # Database setup script
├── templates/            # HTML templates
│   ├── login.html
│   ├── signup.html
│   ├── welcome.html
│   ├── interview.html
│   └── completion.html
└── static/               # Static files
    └── style.css
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `FLASK_SECRET_KEY` | Secret key for Flask sessions | Yes |
| `SUPABASE_URL` | Your Supabase project URL | Yes |
| `SUPABASE_SERVICE_KEY` | Supabase service role key | Yes |
| `SUPABASE_BUCKET` | Storage bucket name | No (default: responses) |
| `SUPABASE_TABLE` | Database table name | No (default: voice_responses) |
| `PORT` | Server port | No (default: 5001) |

## API Endpoints

- `GET /` - Welcome screen (requires login)
- `GET /login` - Login page
- `POST /login` - Authenticate user
- `GET /signup` - Sign up page
- `POST /signup` - Create new user
- `GET /logout` - Logout user
- `GET /interview` - Interview interface
- `POST /api/submit-all-responses` - Submit interview responses
- `GET /completion` - Completion screen
- `GET /test-responses` - Test endpoint to view saved responses

## Browser Requirements

- Chrome or Edge (for best speech recognition support)
- Camera and microphone permissions required
- HTTPS recommended (Render provides this automatically)

## License

MIT

## Support

For issues or questions, please open an issue on GitHub.

