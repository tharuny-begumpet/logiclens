export type UserRole = "student" | "mentor" | "admin";

export type ProgrammingLanguage = "python" | "java" | "c" | "cpp" | "javascript";

export type AIPersona = "socratic_guide" | "strict_interviewer" | "encouraging_mentor";

export interface UserProfile {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  preferred_language: ProgrammingLanguage;
  ai_persona_default: AIPersona;
  bio: string | null;
  avatar_url: string | null;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface RegisterPayload {
  email: string;
  username: string;
  full_name: string;
  password: string;
  preferred_language: ProgrammingLanguage;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface UpdateProfilePayload {
  full_name?: string;
  preferred_language?: ProgrammingLanguage;
  ai_persona_default?: AIPersona;
  bio?: string | null;
  avatar_url?: string | null;
}

export interface MessageResponse {
  message: string;
}

export const LANGUAGE_OPTIONS: ReadonlyArray<{ value: ProgrammingLanguage; label: string }> = [
  { value: "python", label: "Python" },
  { value: "java", label: "Java" },
  { value: "c", label: "C" },
  { value: "cpp", label: "C++" },
  { value: "javascript", label: "JavaScript" },
];

export const AI_PERSONA_OPTIONS: ReadonlyArray<{
  value: AIPersona;
  label: string;
  description: string;
}> = [
  {
    value: "socratic_guide",
    label: "Socratic Guide",
    description: "Asks targeted questions to uncover patterns step by step.",
  },
  {
    value: "strict_interviewer",
    label: "Strict Interviewer",
    description: "Probes edge cases, invariants, and complexity trade-offs.",
  },
  {
    value: "encouraging_mentor",
    label: "Encouraging Mentor",
    description: "Supportive hints that build intuition without giving away code.",
  },
];
