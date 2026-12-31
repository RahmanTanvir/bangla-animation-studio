import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {CharacterRig, Emotion, VisemeShape} from './CharacterRig';

export interface MouthCue {
  start: number;
  end: number;
  value: VisemeShape;
}

export interface BanglaSceneProps {
  backgroundImage: string;
  audioFile: string;
  subtitleText: string;
  speakerNameBn: string;
  emotion: Emotion;
  mouthCues: MouthCue[];
}

export const BanglaScene: React.FC<BanglaSceneProps> = ({
  backgroundImage,
  audioFile,
  subtitleText,
  speakerNameBn,
  emotion,
  mouthCues,
}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const timeSec = frame / fps;

  // Determine active Rhubarb mouth viseme for current timestamp
  const activeCue = mouthCues.find((c) => timeSec >= c.start && timeSec < c.end);
  const viseme: VisemeShape = activeCue ? activeCue.value : 'X';
  const isSpeaking = viseme !== 'X';

  // Cinematic 2.5D slow camera zoom + horizontal parallax drift
  const bgScale = interpolate(frame, [0, durationInFrames], [1.04, 1.13]);
  const bgTranslateX = interpolate(frame, [0, durationInFrames], [-18, 18]);
  const fgTranslateX = interpolate(frame, [0, durationInFrames], [-6, 10]);

  // Smooth fade in / fade out
  const opacity = interpolate(
    frame,
    [0, 12, durationInFrames - 12, durationInFrames],
    [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );

  // Subtle deterministic rain streaks
  const raindrops = Array.from({length: 28}, (_, i) => {
    const x = ((i * 73) % 1920);
    const speed = 26 + (i % 5) * 7;
    const y = ((frame * speed + i * 117) % 1200) - 100;
    return {x, y, len: 36 + (i % 4) * 14};
  });

  return (
    <AbsoluteFill style={{backgroundColor: '#121014', opacity}}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}

      {/* 2.5D Parallax Painterly Background */}
      <AbsoluteFill
        style={{
          transform: `scale(${bgScale}) translateX(${bgTranslateX}px)`,
        }}
      >
        <Img
          src={staticFile(backgroundImage)}
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>

      {/* Warm Veranda Tungsten Glow + Atmospheric Vignette */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(circle at 65% 25%, rgba(255, 200, 110, 0.16) 0%, rgba(16, 18, 28, 0.42) 85%)',
          pointerEvents: 'none',
        }}
      />

      {/* Animated Monsoon Rain Layer */}
      <svg
        width="1920"
        height="1080"
        style={{position: 'absolute', inset: 0, pointerEvents: 'none', opacity: 0.35}}
      >
        {raindrops.map((r, idx) => (
          <line
            key={idx}
            x1={r.x}
            y1={r.y}
            x2={r.x - 10}
            y2={r.y + r.len}
            stroke="#DCE8F5"
            strokeWidth="2"
            strokeLinecap="round"
          />
        ))}
      </svg>

      {/* Layered Character Rig */}
      <div
        style={{
          position: 'absolute',
          left: 240 + fgTranslateX,
          bottom: -20,
        }}
      >
        <CharacterRig
          frame={frame}
          fps={fps}
          viseme={viseme}
          emotion={emotion}
          isSpeaking={isSpeaking}
        />
      </div>

      {/* Bangla Unicode Subtitles (Noto Sans Bengali) */}
      <div
        style={{
          position: 'absolute',
          bottom: 58,
          left: 140,
          right: 140,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        <div
          style={{
            backgroundColor: 'rgba(14, 12, 18, 0.78)',
            border: '1px solid rgba(255, 215, 150, 0.28)',
            borderRadius: 16,
            padding: '16px 34px',
            maxWidth: 1400,
            textAlign: 'center',
          }}
        >
          <div
            style={{
              fontFamily: '"Noto Sans Bengali", sans-serif',
              fontSize: 24,
              fontWeight: 700,
              color: '#F4C675',
              marginBottom: 4,
            }}
          >
            {speakerNameBn}
          </div>
          <div
            style={{
              fontFamily: '"Noto Sans Bengali", sans-serif',
              fontSize: 42,
              fontWeight: 600,
              color: '#FFFDF8',
              lineHeight: 1.4,
            }}
          >
            {subtitleText}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
