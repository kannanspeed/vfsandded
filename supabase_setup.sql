-- Supabase Setup SQL Script
-- Run this in your Supabase SQL Editor (Dashboard > SQL Editor)

-- ============================================
-- 1. CREATE STORAGE BUCKET FOR AUDIO/VIDEO FILES
-- ============================================
-- Note: Storage buckets are created via the Storage UI or API, not SQL
-- Go to: Storage > Create Bucket
-- Name: responses
-- Public: false (private bucket)
-- File size limit: 50MB (or your preference)
-- Allowed MIME types: video/webm, audio/webm, video/mp4, audio/mpeg (optional)

-- If you want to create it via SQL (requires RLS policies):
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'responses',
  'responses',
  false,
  52428800, -- 50MB in bytes
  ARRAY['video/webm', 'audio/webm', 'video/mp4', 'audio/mpeg']
)
ON CONFLICT (id) DO NOTHING;

-- ============================================
-- 2. CREATE STORAGE POLICIES (RLS)
-- ============================================
-- Allow authenticated users to upload files to their own folder
CREATE POLICY "Users can upload their own files"
ON storage.objects FOR INSERT
TO authenticated
WITH CHECK (
  bucket_id = 'responses' AND
  (storage.foldername(name))[1] = auth.uid()::text
);

-- Allow users to read their own files
CREATE POLICY "Users can read their own files"
ON storage.objects FOR SELECT
TO authenticated
USING (
  bucket_id = 'responses' AND
  (storage.foldername(name))[1] = auth.uid()::text
);

-- Allow users to delete their own files
CREATE POLICY "Users can delete their own files"
ON storage.objects FOR DELETE
TO authenticated
USING (
  bucket_id = 'responses' AND
  (storage.foldername(name))[1] = auth.uid()::text
);

-- ============================================
-- 3. CREATE VOICE RESPONSES TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS voice_responses (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  question TEXT NOT NULL,
  transcript TEXT NOT NULL,
  audio_url TEXT,
  video_url TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- ============================================
-- 4. CREATE INDEXES FOR BETTER QUERY PERFORMANCE
-- ============================================
CREATE INDEX IF NOT EXISTS idx_voice_responses_user_id ON voice_responses(user_id);
CREATE INDEX IF NOT EXISTS idx_voice_responses_created_at ON voice_responses(created_at DESC);

-- ============================================
-- 5. ENABLE ROW LEVEL SECURITY (RLS)
-- ============================================
ALTER TABLE voice_responses ENABLE ROW LEVEL SECURITY;

-- ============================================
-- 6. CREATE RLS POLICIES
-- ============================================
-- Users can only see their own responses
CREATE POLICY "Users can view their own responses"
ON voice_responses FOR SELECT
TO authenticated
USING (auth.uid() = user_id);

-- Users can insert their own responses
CREATE POLICY "Users can insert their own responses"
ON voice_responses FOR INSERT
TO authenticated
WITH CHECK (auth.uid() = user_id);

-- Users can update their own responses
CREATE POLICY "Users can update their own responses"
ON voice_responses FOR UPDATE
TO authenticated
USING (auth.uid() = user_id)
WITH CHECK (auth.uid() = user_id);

-- Users can delete their own responses
CREATE POLICY "Users can delete their own responses"
ON voice_responses FOR DELETE
TO authenticated
USING (auth.uid() = user_id);

-- ============================================
-- 7. CREATE FUNCTION TO AUTO-UPDATE updated_at
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = timezone('utc'::text, now());
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to auto-update updated_at
DROP TRIGGER IF EXISTS update_voice_responses_updated_at ON voice_responses;
CREATE TRIGGER update_voice_responses_updated_at
  BEFORE UPDATE ON voice_responses
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();


