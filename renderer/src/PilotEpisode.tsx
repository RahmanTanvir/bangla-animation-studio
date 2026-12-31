import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

export interface MouthCue {
  start: number;
  end: number;
  value: string;
}

export interface SubtitleBeat {
  startSec: number;
  endSec: number;
  speakerId: 'rafi' | 'amma' | 'dokandar' | 'boro_chacha' | 'narrator';
  speakerBn: string;
  textBn: string;
  emotion?: 'neutral' | 'emotional';
}

export interface SceneCharacterConfig {
  characterId: 'rafi' | 'amma' | 'dokandar';
  side: 'left' | 'right' | 'center';
  enterFrom?: 'left' | 'right' | 'none';
  defaultPose?: 'neutral' | 'emotional';
  emotionalAfterSec?: number;
  scale?: number;
  flipX?: boolean;
}

export interface PilotSceneConfig {
  sceneId: string;
  durationInFrames: number;
  backgroundImage: string;
  audioFile: string;
  cameraMove: 'slow_zoom_in' | 'pan_right' | 'close_up_zoom' | 'slow_zoom_out' | 'shot_reverse_shot';
  characters: SceneCharacterConfig[];
  lightingMood: 'monsoon_day' | 'dusk_warm' | 'lantern_night';
  mouthCues: MouthCue[];
  subtitles: SubtitleBeat[];
  isOutro?: boolean;
  incomingCallLabelBn?: string;
  showTitleCard?: boolean;
}

export interface PilotEpisodeProps {
  episodeTitleBn: string;
  scenes: PilotSceneConfig[];
}

interface SpriteMeta {
  src: string;
  mouthX: number; // % of sprite width
  mouthY: number; // % of sprite height
  mouthW: number; // % of sprite width
  leftEyeX: number;
  rightEyeX: number;
  eyeY: number;
  eyeW: number;
  skinTone: string;
  eyelidTone: string;
  lipTone: string;
  hasBeard?: boolean;
}

const SPRITE_CATALOG: Record<'rafi' | 'amma' | 'dokandar', Record<'neutral' | 'emotional', SpriteMeta>> = {
  rafi: {
    neutral: {
      src: 'char_rafi_painterly.png',
      mouthX: 43.0,
      mouthY: 37.4,
      mouthW: 9.8,
      leftEyeX: 36.0,
      rightEyeX: 49.0,
      eyeY: 27.0,
      eyeW: 6.2,
      skinTone: '#D69E6B',
      eyelidTone: '#BD875B',
      lipTone: '#7B4635',
    },
    emotional: {
      src: 'char_rafi_shocked.png',
      mouthX: 41.5,
      mouthY: 33.7,
      mouthW: 9.8,
      leftEyeX: 34.5,
      rightEyeX: 49.0,
      eyeY: 22.0,
      eyeW: 6.8,
      skinTone: '#D69E6B',
      eyelidTone: '#BD875B',
      lipTone: '#7B4635',
    },
  },
  amma: {
    neutral: {
      src: 'char_amma_painterly.png',
      mouthX: 54.0,
      mouthY: 31.2,
      mouthW: 8.2,
      leftEyeX: 48.0,
      rightEyeX: 60.5,
      eyeY: 22.5,
      eyeW: 6.0,
      skinTone: '#DDA77B',
      eyelidTone: '#C58F65',
      lipTone: '#8C4E41',
    },
    emotional: {
      src: 'char_amma_pleading.png',
      mouthX: 58.0,
      mouthY: 28.0,
      mouthW: 9.6,
      leftEyeX: 51.0,
      rightEyeX: 67.0,
      eyeY: 18.5,
      eyeW: 7.2,
      skinTone: '#DDA77B',
      eyelidTone: '#C58F65',
      lipTone: '#8C4E41',
    },
  },
  dokandar: {
    neutral: {
      src: 'char_dokandar_neutral.png',
      mouthX: 62.5,
      mouthY: 26.2,
      mouthW: 11.0,
      leftEyeX: 56.5,
      rightEyeX: 68.5,
      eyeY: 16.5,
      eyeW: 6.2,
      skinTone: '#BA835C',
      eyelidTone: '#9F6B48',
      lipTone: '#633829',
      hasBeard: true,
    },
    emotional: {
      src: 'char_dokandar_serious.png',
      mouthX: 62.5,
      mouthY: 26.2,
      mouthW: 11.0,
      leftEyeX: 56.5,
      rightEyeX: 68.5,
      eyeY: 16.5,
      eyeW: 6.2,
      skinTone: '#BA835C',
      eyelidTone: '#9F6B48',
      lipTone: '#633829',
      hasBeard: true,
    },
  },
};

const VisemeMouthOverlay: React.FC<{
  viseme: string;
  meta: SpriteMeta;
}> = ({viseme, meta}) => {
  // When resting (X or A), let the original painterly closed mouth show naturally!
  if (!viseme || viseme === 'X' || viseme === 'A') {
    return null;
  }

  let rx = 24;
  let ry = 10;
  let showTeeth = false;
  let showTongue = false;

  switch (viseme) {
    case 'B':
      rx = 22;
      ry = 7;
      showTeeth = true;
      break;
    case 'C':
      rx = 25;
      ry = 13;
      showTeeth = true;
      showTongue = true;
      break;
    case 'D':
      rx = 27;
      ry = 18;
      showTeeth = true;
      showTongue = true;
      break;
    case 'E':
      rx = 18;
      ry = 14;
      showTongue = true;
      break;
    case 'F':
      rx = 13;
      ry = 11;
      break;
    case 'G':
      rx = 22;
      ry = 8;
      showTeeth = true;
      break;
    case 'H':
      rx = 24;
      ry = 14;
      showTeeth = true;
      showTongue = true;
      break;
    default:
      return null;
  }

  return (
    <svg
      viewBox="0 0 100 60"
      style={{
        position: 'absolute',
        left: `${meta.mouthX}%`,
        top: `${meta.mouthY}%`,
        width: `${meta.mouthW}%`,
        height: 'auto',
        transform: 'translate(-50%, -50%)',
        pointerEvents: 'none',
      }}
    >
      {/* Subtle skin/beard blend patch behind animated mouth */}
      <ellipse
        cx="50"
        cy="30"
        rx={rx + 8}
        ry={ry + 6}
        fill={meta.hasBeard ? '#6D655F' : meta.skinTone}
        opacity={meta.hasBeard ? 0.55 : 0.72}
      />
      {/* Mouth cavity */}
      <ellipse
        cx="50"
        cy="30"
        rx={rx}
        ry={ry}
        fill="#3F1616"
        stroke={meta.lipTone}
        strokeWidth="3.2"
      />
      {/* Upper teeth */}
      {showTeeth && (
        <path
          d={`M ${50 - rx * 0.68} ${30 - ry * 0.35} Q 50 ${30 - ry * 0.1} ${50 + rx * 0.68} ${30 - ry * 0.35}`}
          stroke="#F4ECE1"
          strokeWidth="4.2"
          strokeLinecap="round"
          fill="none"
        />
      )}
      {/* Tongue */}
      {showTongue && (
        <ellipse
          cx="50"
          cy={30 + ry * 0.45}
          rx={rx * 0.52}
          ry={Math.max(3, ry * 0.32)}
          fill="#A94F4E"
        />
      )}
    </svg>
  );
};

const EyelidBlinkOverlay: React.FC<{
  frame: number;
  meta: SpriteMeta;
  seedOffset: number;
}> = ({frame, meta, seedOffset}) => {
  // Deterministic natural blink every ~3.8s (92 frames at 24fps)
  const cycle = (frame + seedOffset) % 92;
  const blinkAmount =
    cycle >= 84 && cycle <= 90
      ? interpolate(cycle, [84, 87, 90], [0, 1, 0], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

  if (blinkAmount <= 0.05) {
    return null;
  }

  return (
    <>
      {[meta.leftEyeX, meta.rightEyeX].map((ex, idx) => (
        <div
          key={idx}
          style={{
            position: 'absolute',
            left: `${ex}%`,
            top: `${meta.eyeY}%`,
            width: `${meta.eyeW}%`,
            height: `${meta.eyeW * 0.42 * blinkAmount}%`,
            transform: 'translate(-50%, -50%)',
            backgroundColor: meta.eyelidTone,
            borderBottom: '2.5px solid #2F1E16',
            borderRadius: '50%',
            opacity: Math.min(1, blinkAmount * 1.15),
            pointerEvents: 'none',
          }}
        />
      ))}
    </>
  );
};

const AnimatedCharacter: React.FC<{
  cfg: SceneCharacterConfig;
  frame: number;
  fps: number;
  t: number;
  isSpeaking: boolean;
  viseme: string;
  pose: 'neutral' | 'emotional';
}> = ({cfg, frame, fps, t, isSpeaking, viseme, pose}) => {
  const meta = SPRITE_CATALOG[cfg.characterId][pose];
  const seedOffset = cfg.characterId === 'rafi' ? 11 : cfg.characterId === 'amma' ? 37 : 63;

  // 1. Real physical walk-in entrance (only during first 1.5s if enterFrom is set)
  const walkFrames = 36; // 1.5 seconds at 24fps
  let walkX = 0;
  let walkStepY = 0;
  if (cfg.enterFrom && cfg.enterFrom !== 'none') {
    const startOffset = cfg.enterFrom === 'left' ? -360 : 360;
    walkX = interpolate(frame, [0, walkFrames], [startOffset, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.out(Easing.cubic),
    });
    const walkWeight = interpolate(frame, [0, walkFrames - 4, walkFrames], [1, 1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
    // Realistic walking stride arc ONLY while feet are moving
    walkStepY = -Math.abs(Math.sin((frame / fps) * Math.PI * 2.4)) * 12 * walkWeight;
  }

  // 2. Calm, organic breathing (0.24 Hz — NEVER vibrating!)
  const breathY = Math.sin((frame / fps) * Math.PI * 0.48 + seedOffset) * 3.0;

  // 3. Purposeful slow body lean when speaking (smooth slow sway, zero jitter)
  const leanDir = cfg.side === 'left' ? 1 : -1;
  const speakLean = isSpeaking
    ? leanDir * (0.9 + Math.sin((frame / fps) * 1.15) * 0.65)
    : Math.sin((frame / fps) * 0.45 + seedOffset) * 0.25;
  const speakForwardScale = isSpeaking ? 1.018 : 0.995;

  const baseScale = cfg.scale ?? 1.0;
  const flipScale = cfg.flipX ? -1 : 1;

  const leftPos = cfg.side === 'left' ? 115 : cfg.side === 'center' ? 630 : undefined;
  const rightPos = cfg.side === 'right' ? 115 : undefined;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: -18,
        left: leftPos,
        right: rightPos,
        height: 760,
        transform: `translateX(${walkX}px) translateY(${breathY + walkStepY}px) scale(${baseScale * speakForwardScale}) rotate(${speakLean}deg)`,
        transformOrigin: '50% 92%',
        filter: isSpeaking
          ? 'drop-shadow(0px 18px 28px rgba(0, 0, 0, 0.58)) brightness(1.05)'
          : 'drop-shadow(0px 16px 24px rgba(0, 0, 0, 0.52)) brightness(0.88)',
      }}
    >
      <div
        style={{
          position: 'relative',
          height: '100%',
          display: 'inline-block',
          transform: `scaleX(${flipScale})`,
        }}
      >
        <Img
          src={staticFile(meta.src)}
          style={{
            height: 760,
            width: 'auto',
            display: 'block',
            objectFit: 'contain',
          }}
        />
        {/* Real Eyelid Blink */}
        <EyelidBlinkOverlay frame={frame} meta={meta} seedOffset={seedOffset} />
        {/* Real Rhubarb Lip-Synced Mouth (only active when this character is speaking) */}
        {isSpeaking && <VisemeMouthOverlay viseme={viseme} meta={meta} />}
      </div>
    </div>
  );
};

export const SceneView: React.FC<{scene: PilotSceneConfig; episodeTitleBn: string}> = ({
  scene,
  episodeTitleBn,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const dur = scene.durationInFrames;

  const activeCue = scene.mouthCues.find((c) => t >= c.start && t < c.end);
  const currentViseme = activeCue ? activeCue.value : 'X';
  const voiceActive = Boolean(activeCue && activeCue.value !== 'X');

  const activeSub =
    scene.subtitles.find((s) => t >= s.startSec && t < s.endSec) ||
    scene.subtitles[scene.subtitles.length - 1];

  const activeSpeakerId = activeSub?.speakerId ?? 'narrator';

  // Dynamic camera choreography (including shot-reverse-shot focus on active speaker!)
  let camScale = 1.05;
  let camX = 0;
  let camY = 0;

  if (scene.cameraMove === 'shot_reverse_shot') {
    const speakerChar = scene.characters.find((c) => c.characterId === activeSpeakerId);
    if (frame < 48) {
      // Wide establishing shot in opening 2s
      camScale = interpolate(frame, [0, 48], [1.0, 1.04]);
      camX = 0;
      camY = 0;
    } else if (speakerChar?.side === 'left') {
      camScale = 1.13 + Math.sin(t * 0.25) * 0.015;
      camX = 95;
      camY = 18;
    } else if (speakerChar?.side === 'right') {
      camScale = 1.13 + Math.sin(t * 0.25) * 0.015;
      camX = -95;
      camY = 18;
    } else {
      camScale = 1.06;
      camX = 0;
      camY = 0;
    }
  } else if (scene.cameraMove === 'slow_zoom_in') {
    camScale = interpolate(frame, [0, dur], [1.02, 1.13]);
    camX = interpolate(frame, [0, dur], [-14, 14]);
  } else if (scene.cameraMove === 'pan_right') {
    camScale = 1.10;
    camX = interpolate(frame, [0, dur], [-36, 36]);
  } else if (scene.cameraMove === 'close_up_zoom') {
    camScale = interpolate(frame, [0, dur], [1.05, 1.18]);
    camX = interpolate(frame, [0, dur], [10, -12]);
  } else {
    camScale = interpolate(frame, [0, dur], [1.14, 1.02]);
    camX = interpolate(frame, [0, dur], [0, -10]);
  }

  const opacity = interpolate(frame, [0, 10, dur - 10, dur], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const flicker = 0.14 + Math.sin(frame * 0.25) * 0.025;
  const moodGradient =
    scene.lightingMood === 'lantern_night'
      ? `radial-gradient(circle at 28% 58%, rgba(255, 180, 80, ${flicker + 0.08}) 0%, rgba(6, 10, 20, 0.58) 82%)`
      : scene.lightingMood === 'dusk_warm'
      ? `radial-gradient(circle at 42% 28%, rgba(255, 196, 102, ${flicker + 0.04}) 0%, rgba(10, 12, 22, 0.46) 85%)`
      : 'radial-gradient(circle at 65% 25%, rgba(255, 200, 110, 0.12) 0%, rgba(12, 16, 26, 0.36) 85%)';

  const raindrops = Array.from({length: 26}, (_, i) => {
    const x = (i * 79) % 1920;
    const speed = 26 + (i % 5) * 6;
    const y = ((frame * speed + i * 113) % 1200) - 100;
    return {x, y, len: 34 + (i % 4) * 12};
  });

  const callPulse = 1 + Math.sin(frame * 0.35) * 0.04;

  return (
    <AbsoluteFill style={{backgroundColor: '#0A090E', opacity}}>
      <Audio src={staticFile(scene.audioFile)} />

      {/* Unified Camera Stage (Background + Characters move together in parallax!) */}
      <AbsoluteFill
        style={{
          transform: `scale(${camScale}) translate(${camX}px, ${camY}px)`,
          transformOrigin: '50% 45%',
        }}
      >
        {/* Painterly Environment */}
        <AbsoluteFill>
          <Img
            src={staticFile(scene.backgroundImage)}
            style={{width: '100%', height: '100%', objectFit: 'cover'}}
          />
        </AbsoluteFill>

        {/* Atmospheric Lighting */}
        <AbsoluteFill style={{background: moodGradient, pointerEvents: 'none'}} />

        {/* Characters On Screen */}
        {scene.characters.map((ch) => {
          const isCharSpeaking = voiceActive && activeSpeakerId === ch.characterId;
          const pose: 'neutral' | 'emotional' =
            activeSub?.emotion === 'emotional' && activeSpeakerId === ch.characterId
              ? 'emotional'
              : ch.emotionalAfterSec !== undefined && t >= ch.emotionalAfterSec
              ? 'emotional'
              : ch.defaultPose || 'neutral';

          return (
            <AnimatedCharacter
              key={ch.characterId}
              cfg={ch}
              frame={frame}
              fps={fps}
              t={t}
              isSpeaking={isCharSpeaking}
              viseme={currentViseme}
              pose={pose}
            />
          );
        })}
      </AbsoluteFill>

      {/* Foreground Animated Monsoon Rain */}
      <svg
        width="1920"
        height="1080"
        style={{position: 'absolute', inset: 0, pointerEvents: 'none', opacity: 0.26}}
      >
        {raindrops.map((r, idx) => (
          <line
            key={idx}
            x1={r.x}
            y1={r.y}
            x2={r.x - 9}
            y2={r.y + r.len}
            stroke="#DCE8F5"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        ))}
      </svg>

      {/* Episode Title Card in Opening 4.5s */}
      {scene.showTitleCard && frame < 115 && (
        <div
          style={{
            position: 'absolute',
            top: 42,
            left: 52,
            backgroundColor: 'rgba(14, 12, 18, 0.80)',
            borderLeft: '6px solid #E53935',
            padding: '12px 26px',
            borderRadius: '0 12px 12px 0',
            opacity: interpolate(frame, [0, 12, 95, 115], [0, 1, 1, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
            }),
          }}
        >
          <div
            style={{
              fontFamily: '"Noto Sans Bengali", sans-serif',
              fontSize: 30,
              fontWeight: 700,
              color: '#FFF7E6',
            }}
          >
            {episodeTitleBn}
          </div>
        </div>
      )}

      {/* Cliffhanger Incoming Call Overlay (Scene 10) */}
      {scene.incomingCallLabelBn && frame >= 72 && (
        <div
          style={{
            position: 'absolute',
            top: 110,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              transform: `scale(${callPulse})`,
              backgroundColor: 'rgba(16, 20, 28, 0.90)',
              border: '2px solid rgba(76, 217, 100, 0.85)',
              borderRadius: 24,
              padding: '22px 48px',
              textAlign: 'center',
              boxShadow: '0 0 42px rgba(76, 217, 100, 0.35)',
            }}
          >
            <div
              style={{
                fontFamily: '"Noto Sans Bengali", sans-serif',
                fontSize: 22,
                fontWeight: 600,
                color: '#7CE89A',
                marginBottom: 6,
              }}
            >
              ইনকামিং কল...
            </div>
            <div
              style={{
                fontFamily: '"Noto Sans Bengali", sans-serif',
                fontSize: 52,
                fontWeight: 700,
                color: '#FFFFFF',
              }}
            >
              {scene.incomingCallLabelBn}
            </div>
          </div>
        </div>
      )}

      {/* Bangla Unicode Subtitles */}
      {activeSub && (
        <div
          style={{
            position: 'absolute',
            bottom: scene.isOutro ? 104 : 44,
            left: 110,
            right: 110,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              backgroundColor: 'rgba(10, 8, 14, 0.84)',
              border: '1px solid rgba(255, 215, 150, 0.32)',
              borderRadius: 16,
              padding: '14px 34px',
              maxWidth: 1520,
              textAlign: 'center',
            }}
          >
            <div
              style={{
                fontFamily: '"Noto Sans Bengali", sans-serif',
                fontSize: 23,
                fontWeight: 700,
                color: activeSub.speakerId === 'boro_chacha' ? '#FF6B6B' : '#F4C675',
                marginBottom: 4,
              }}
            >
              {activeSub.speakerBn}
            </div>
            <div
              style={{
                fontFamily: '"Noto Sans Bengali", sans-serif',
                fontSize: 36,
                fontWeight: 600,
                color: '#FFFDF8',
                lineHeight: 1.4,
              }}
            >
              {activeSub.textBn}
            </div>
          </div>
        </div>
      )}

      {/* Urgent Subscribe Push Banner on Cliffhanger Ending */}
      {scene.isOutro && (
        <div
          style={{
            position: 'absolute',
            bottom: 22,
            left: 0,
            right: 0,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              backgroundColor: 'rgba(186, 28, 36, 0.92)',
              border: '2px solid #FFD666',
              borderRadius: 12,
              padding: '10px 30px',
              fontFamily: '"Noto Sans Bengali", sans-serif',
              fontSize: 26,
              fontWeight: 700,
              color: '#FFFFFF',
              boxShadow: '0 6px 24px rgba(0,0,0,0.65)',
            }}
          >
            আগামীকাল আসছে ২য় পর্ব — এখনই সাবস্ক্রাইব করে বেল বাটন চাপুন
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const SingleSceneComp: React.FC<{
  episodeTitleBn: string;
  scene: PilotSceneConfig;
}> = ({episodeTitleBn, scene}) => {
  return <SceneView scene={scene} episodeTitleBn={episodeTitleBn} />;
};

export const PilotEpisode: React.FC<PilotEpisodeProps> = ({episodeTitleBn, scenes}) => {
  let offset = 0;
  return (
    <AbsoluteFill style={{backgroundColor: '#0A090E'}}>
      {scenes.map((scene) => {
        const from = offset;
        offset += scene.durationInFrames;
        return (
          <Sequence key={scene.sceneId} from={from} durationInFrames={scene.durationInFrames}>
            <SceneView scene={scene} episodeTitleBn={episodeTitleBn} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
