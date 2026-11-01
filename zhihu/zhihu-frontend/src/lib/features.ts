// Feature flags. Voice mock interview (SenseAudio realtime) is paused; backend code is kept.
// Set NEXT_PUBLIC_VOICE_INTERVIEW_ENABLED=true at build time to re-enable the UI entry.
export const VOICE_INTERVIEW_ENABLED = process.env.NEXT_PUBLIC_VOICE_INTERVIEW_ENABLED === "true";
