import React from 'react';
import {interpolate} from 'remotion';

export type VisemeShape = 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G' | 'H' | 'X';
export type Emotion = 'neutral' | 'warm' | 'sad' | 'nostalgic' | 'tense';

interface CharacterRigProps {
  frame: number;
  fps: number;
  viseme: VisemeShape;
  emotion: Emotion;
  isSpeaking: boolean;
}

const renderMouth = (viseme: VisemeShape) => {
  switch (viseme) {
    case 'A': // Closed pressed lips (M/B/P)
      return <path d="M 184 218 Q 200 220 216 218" stroke="#6E352C" strokeWidth="3.2" fill="none" strokeLinecap="round" />;
    case 'B': // Slightly open teeth/consonant
      return (
        <g>
          <path d="M 183 216 Q 200 223 217 216 Q 200 213 183 216 Z" fill="#5A2320" stroke="#6E352C" strokeWidth="2" />
          <path d="M 188 216 Q 200 218 212 216" stroke="#F8F3EC" strokeWidth="2.2" fill="none" />
        </g>
      );
    case 'C': // Medium open vowel (E/AE)
      return (
        <g>
          <path d="M 182 215 Q 200 230 218 215 Q 200 211 182 215 Z" fill="#5A2320" stroke="#6E352C" strokeWidth="2" />
          <path d="M 190 223 Q 200 220 210 223" stroke="#B85D5B" strokeWidth="3" fill="none" strokeLinecap="round" />
        </g>
      );
    case 'D': // Wide open vowel (AA)
      return (
        <g>
          <ellipse cx="200" cy="221" rx="16" ry="11" fill="#4E1D1B" stroke="#6E352C" strokeWidth="2.2" />
          <path d="M 188 215 Q 200 217 212 215" stroke="#F8F3EC" strokeWidth="2.5" fill="none" />
          <ellipse cx="200" cy="227" rx="9" ry="4" fill="#B85D5B" />
        </g>
      );
    case 'E': // Rounded medium (O)
      return <ellipse cx="200" cy="220" rx="10" ry="8" fill="#4E1D1B" stroke="#6E352C" strokeWidth="2.2" />;
    case 'F': // Pursed lips (U/W)
      return <ellipse cx="200" cy="220" rx="6.5" ry="6" fill="#4E1D1B" stroke="#6E352C" strokeWidth="2.4" />;
    case 'G': // Upper teeth on lower lip (F/V)
      return (
        <g>
          <path d="M 185 216 Q 200 223 215 216" stroke="#6E352C" strokeWidth="2.5" fill="#5A2320" />
          <rect x="192" y="215" width="16" height="3.5" rx="1" fill="#F8F3EC" />
        </g>
      );
    case 'H': // Open tongue raised (L)
      return (
        <g>
          <path d="M 184 215 Q 200 229 216 215 Q 200 212 184 215 Z" fill="#5A2320" stroke="#6E352C" strokeWidth="2" />
          <path d="M 192 221 Q 200 216 208 221" stroke="#C86A66" strokeWidth="3.5" fill="none" strokeLinecap="round" />
        </g>
      );
    case 'X': // Rest / gentle warm smile
    default:
      return <path d="M 185 216 Q 200 224 215 216" stroke="#6E352C" strokeWidth="2.8" fill="none" strokeLinecap="round" />;
  }
};

export const CharacterRig: React.FC<CharacterRigProps> = ({
  frame,
  fps,
  viseme,
  emotion,
  isSpeaking,
}) => {
  // Procedural breathing (0.28 Hz)
  const breathY = Math.sin((frame / fps) * Math.PI * 0.56) * 3.5;
  const breathScale = 1 + Math.sin((frame / fps) * Math.PI * 0.56) * 0.008;

  // Deterministic blink every ~3.6 seconds (86 frames at 24fps)
  const blinkCycle = frame % 86;
  const isBlinking = blinkCycle >= 78 && blinkCycle <= 82;
  const eyeScaleY = isBlinking
    ? interpolate(blinkCycle, [78, 80, 82], [1, 0.08, 1])
    : 1;

  // Gentle natural head nod when speaking
  const headRotate = isSpeaking
    ? Math.sin((frame / fps) * 4.2) * 2.2 + Math.cos((frame / fps) * 1.7) * 1.1
    : Math.sin((frame / fps) * 0.9) * 0.9;

  const browOffsetY = emotion === 'sad' || emotion === 'nostalgic' ? -2 : 0;
  const browTilt = emotion === 'sad' ? -6 : emotion === 'warm' ? 3 : 0;

  return (
    <svg
      viewBox="0 0 400 540"
      style={{
        width: 520,
        height: 700,
        overflow: 'visible',
        filter: 'drop-shadow(0px 14px 24px rgba(15, 10, 8, 0.45))',
      }}
    >
      {/* Torso & Cream-Maroon Cotton Saree (breathing layer) */}
      <g transform={`translate(0, ${breathY}) scale(${breathScale})`} style={{transformOrigin: '200px 440px'}}>
        {/* Back hair bun (Khopa) */}
        <circle cx="200" cy="145" r="56" fill="#2B282A" />
        <ellipse cx="200" cy="198" rx="22" ry="26" fill="#C9926B" />

        {/* Shoulders & Cream Saree Blouse */}
        <path
          d="M 88 330 Q 112 260 165 248 L 235 248 Q 288 260 312 330 L 332 540 L 68 540 Z"
          fill="#EDE1CD"
          stroke="#4A3528"
          strokeWidth="3"
        />
        {/* Maroon Saree Aanchal draped diagonally */}
        <path
          d="M 122 258 Q 185 335 305 395 L 332 540 L 142 540 Q 118 410 122 258 Z"
          fill="#8A2D36"
          stroke="#4A1A1F"
          strokeWidth="3"
        />
        {/* Golden Woven Saree Border (Paar) */}
        <path
          d="M 126 266 Q 188 342 308 403"
          stroke="#D7A756"
          strokeWidth="10"
          fill="none"
        />
        <path
          d="M 126 266 Q 188 342 308 403"
          stroke="#5E1D24"
          strokeWidth="2"
          strokeDasharray="6 6"
          fill="none"
        />
      </g>

      {/* Head Group (pivots at neck with subtle speech nod) */}
      <g transform={`translate(0, ${breathY * 0.7}) rotate(${headRotate} 200 245)`}>
        {/* Ears */}
        <ellipse cx="136" cy="178" rx="11" ry="17" fill="#C9926B" stroke="#5A3926" strokeWidth="2.2" />
        <ellipse cx="264" cy="178" rx="11" ry="17" fill="#C9926B" stroke="#5A3926" strokeWidth="2.2" />
        {/* Small gold earrings */}
        <circle cx="136" cy="194" r="4" fill="#E1B254" stroke="#7A5618" strokeWidth="1.2" />
        <circle cx="264" cy="194" r="4" fill="#E1B254" stroke="#7A5618" strokeWidth="1.2" />

        {/* Face Base */}
        <path
          d="M 140 148 Q 140 94 200 94 Q 260 94 260 148 Q 262 218 200 246 Q 138 218 140 148 Z"
          fill="#D9A37C"
          stroke="#5A3926"
          strokeWidth="2.6"
        />
        {/* Warm cheek blush */}
        <ellipse cx="164" cy="196" rx="14" ry="8" fill="#C97363" opacity="0.28" />
        <ellipse cx="236" cy="196" rx="14" ry="8" fill="#C97363" opacity="0.28" />

        {/* Hairline with natural silver-streaked parting */}
        <path
          d="M 136 155 Q 136 86 200 84 Q 264 86 264 155 Q 248 118 200 116 Q 152 118 136 155 Z"
          fill="#2F2C2E"
          stroke="#1D1B1C"
          strokeWidth="2"
        />
        <path d="M 164 102 Q 182 112 198 115" stroke="#B7B3B0" strokeWidth="3.5" fill="none" opacity="0.7" strokeLinecap="round" />
        <path d="M 236 102 Q 218 112 202 115" stroke="#B7B3B0" strokeWidth="3.5" fill="none" opacity="0.7" strokeLinecap="round" />

        {/* Small maroon tip (bindi) */}
        <circle cx="200" cy="146" r="3.2" fill="#8A2D36" />

        {/* Eyebrows */}
        <path
          d={`M 157 ${154 + browOffsetY} Q 172 ${147 + browOffsetY + browTilt} 187 ${153 + browOffsetY}`}
          stroke="#2F2C2E"
          strokeWidth="3.2"
          fill="none"
          strokeLinecap="round"
        />
        <path
          d={`M 213 ${153 + browOffsetY} Q 228 ${147 + browOffsetY + browTilt} 243 ${154 + browOffsetY}`}
          stroke="#2F2C2E"
          strokeWidth="3.2"
          fill="none"
          strokeLinecap="round"
        />

        {/* Eyes (with procedural blink) */}
        <g transform={`translate(172, 170) scale(1, ${eyeScaleY}) translate(-172, -170)`}>
          <ellipse cx="172" cy="170" rx="12" ry="8.5" fill="#FDF9F3" stroke="#3B271D" strokeWidth="2" />
          <circle cx="173" cy="170" r="5.5" fill="#2A1C16" />
          <circle cx="175" cy="168" r="1.8" fill="#FFFFFF" />
        </g>
        <g transform={`translate(228, 170) scale(1, ${eyeScaleY}) translate(-228, -170)`}>
          <ellipse cx="228" cy="170" rx="12" ry="8.5" fill="#FDF9F3" stroke="#3B271D" strokeWidth="2" />
          <circle cx="227" cy="170" r="5.5" fill="#2A1C16" />
          <circle cx="229" cy="168" r="1.8" fill="#FFFFFF" />
        </g>

        {/* Nose */}
        <path d="M 200 168 Q 196 188 202 195 Q 207 196 205 192" stroke="#8C593D" strokeWidth="2.3" fill="none" strokeLinecap="round" />

        {/* Rhubarb Lip-Synced Mouth */}
        {renderMouth(viseme)}
      </g>
    </svg>
  );
};
