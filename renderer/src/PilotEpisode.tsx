import React from 'react';
import {
  AbsoluteFill,
  Audio,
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
  speakerBn: string;
  textBn: string;
}

export interface PilotSceneConfig {
  sceneId: string;
  durationInFrames: number;
  backgroundImage: string;
  audioFile: string;
  cameraMove: 'slow_zoom_in' | 'pan_right' | 'close_up_zoom' | 'slow_zoom_out';
  showAmma: boolean;
  showRafi: boolean;
  ammaPosition?: 'left' | 'center';
  rafiPosition?: 'right' | 'center';
  activeSpeaker: 'amma' | 'rafi' | 'both' | 'narrator';
  lightingMood: 'monsoon_day' | 'dusk_warm' | 'lantern_night';
  mouthCues: MouthCue[];
  subtitles: SubtitleBeat[];
  isOutro?: boolean;
}

export interface PilotEpisodeProps {
  episodeTitleBn: string;
  scenes: PilotSceneConfig[];
}

const PainterlyCharacter: React.FC<{
  src: string;
  frame: number;
  fps: number;
  isSpeaking: boolean;
  side: 'left' | 'right' | 'center';
  scale?: number;
}> = ({src, frame, fps, isSpeaking, side, scale = 1}) => {
  // Subtle organic breathing + speech cadence nod
  const breathY = Math.sin((frame / fps) * Math.PI * 0.52) * 4.5;
  const breathScale = 1 + Math.sin((frame / fps) * Math.PI * 0.52) * 0.008;
  const speakBounce = isSpeaking ? Math.sin((frame / fps) * 7.5) * 2.2 : 0;
  const speakTilt = isSpeaking ? Math.sin((frame / fps) * 3.8) * 1.1 : Math.sin((frame / fps) * 0.7) * 0.4;

  const leftPos = side === 'left' ? 120 : side === 'center' ? 620 : undefined;
  const rightPos = side === 'right' ? 120 : undefined;

  return (
    <div
      style={{
        position: 'absolute',
        bottom: -24,
        left: leftPos,
        right: rightPos,
        transform: `translateY(${breathY + speakBounce}px) scale(${scale * breathScale}) rotate(${speakTilt}deg)`,
        transformOrigin: '50% 90%',
        filter: isSpeaking
          ? 'drop-shadow(0px 18px 28px rgba(0, 0, 0, 0.55)) brightness(1.03)'
          : 'drop-shadow(0px 16px 24px rgba(0, 0, 0, 0.55)) brightness(0.92)',
      }}
    >
      <Img
        src={staticFile(src)}
        style={{
          height: 760,
          width: 'auto',
          objectFit: 'contain',
        }}
      />
    </div>
  );
};

const SceneView: React.FC<{scene: PilotSceneConfig; episodeTitleBn: string}> = ({
  scene,
  episodeTitleBn,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const dur = scene.durationInFrames;

  const activeCue = scene.mouthCues.find((c) => t >= c.start && t < c.end);
  const voiceActive = Boolean(activeCue && activeCue.value !== 'X');

  // Camera choreography
  let bgScale = 1.06;
  let bgX = 0;
  if (scene.cameraMove === 'slow_zoom_in') {
    bgScale = interpolate(frame, [0, dur], [1.03, 1.12]);
    bgX = interpolate(frame, [0, dur], [-14, 14]);
  } else if (scene.cameraMove === 'pan_right') {
    bgScale = 1.1;
    bgX = interpolate(frame, [0, dur], [-36, 36]);
  } else if (scene.cameraMove === 'close_up_zoom') {
    bgScale = interpolate(frame, [0, dur], [1.08, 1.18]);
    bgX = interpolate(frame, [0, dur], [12, -12]);
  } else {
    bgScale = interpolate(frame, [0, dur], [1.14, 1.03]);
    bgX = interpolate(frame, [0, dur], [0, -10]);
  }

  const opacity = interpolate(frame, [0, 14, dur - 14, dur], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const activeSub =
    scene.subtitles.find((s) => t >= s.startSec && t < s.endSec) ||
    scene.subtitles[scene.subtitles.length - 1];

  const ammaSpeaking =
    voiceActive &&
    (scene.activeSpeaker === 'amma' ||
      (scene.activeSpeaker === 'both' && activeSub?.speakerBn === 'আম্মা'));
  const rafiSpeaking =
    voiceActive &&
    (scene.activeSpeaker === 'rafi' ||
      (scene.activeSpeaker === 'both' && activeSub?.speakerBn === 'রাফি'));

  // Subtle lantern flicker on warm/night moods
  const flicker = 0.14 + Math.sin(frame * 0.25) * 0.025;
  const moodGradient =
    scene.lightingMood === 'lantern_night'
      ? `radial-gradient(circle at 28% 58%, rgba(255, 185, 85, ${flicker + 0.08}) 0%, rgba(8, 12, 22, 0.56) 82%)`
      : scene.lightingMood === 'dusk_warm'
      ? `radial-gradient(circle at 42% 28%, rgba(255, 196, 102, ${flicker + 0.04}) 0%, rgba(12, 14, 24, 0.44) 85%)`
      : 'radial-gradient(circle at 65% 25%, rgba(255, 200, 110, 0.14) 0%, rgba(14, 18, 28, 0.38) 85%)';

  const raindrops = Array.from({length: 26}, (_, i) => {
    const x = (i * 79) % 1920;
    const speed = 25 + (i % 5) * 6;
    const y = ((frame * speed + i * 113) % 1200) - 100;
    return {x, y, len: 34 + (i % 4) * 12};
  });

  return (
    <AbsoluteFill style={{backgroundColor: '#0E0D12', opacity}}>
      <Audio src={staticFile(scene.audioFile)} />

      {/* 2.5D Parallax Painterly Environment */}
      <AbsoluteFill style={{transform: `scale(${bgScale}) translateX(${bgX}px)`}}>
        <Img
          src={staticFile(scene.backgroundImage)}
          style={{width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </AbsoluteFill>

      {/* Atmospheric Lighting & Vignette */}
      <AbsoluteFill style={{background: moodGradient, pointerEvents: 'none'}} />

      {/* Subtle Monsoon Rain Overlay */}
      <svg
        width="1920"
        height="1080"
        style={{position: 'absolute', inset: 0, pointerEvents: 'none', opacity: 0.28}}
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

      {/* Painterly Character Sprites (Style-Matched) */}
      {scene.showAmma && (
        <PainterlyCharacter
          src="char_amma_painterly.png"
          frame={frame}
          fps={fps}
          isSpeaking={ammaSpeaking}
          side={scene.ammaPosition || 'left'}
        />
      )}
      {scene.showRafi && (
        <PainterlyCharacter
          src="char_rafi_painterly.png"
          frame={frame}
          fps={fps}
          isSpeaking={rafiSpeaking}
          side={scene.rafiPosition || 'right'}
        />
      )}

      {/* Episode Title Watermark in Opening 4 Seconds of Scene 1 */}
      {scene.sceneId === 'sc_01' && frame < 110 && (
        <div
          style={{
            position: 'absolute',
            top: 44,
            left: 56,
            backgroundColor: 'rgba(14, 12, 18, 0.72)',
            borderLeft: '5px solid #F4C675',
            padding: '12px 24px',
            borderRadius: '0 12px 12px 0',
            opacity: interpolate(frame, [0, 15, 90, 110], [0, 1, 1, 0], {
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

      {/* Bangla Unicode Subtitles */}
      {activeSub && (
        <div
          style={{
            position: 'absolute',
            bottom: scene.isOutro ? 96 : 52,
            left: 120,
            right: 120,
            display: 'flex',
            justifyContent: 'center',
          }}
        >
          <div
            style={{
              backgroundColor: 'rgba(12, 10, 16, 0.80)',
              border: '1px solid rgba(255, 215, 150, 0.30)',
              borderRadius: 16,
              padding: '16px 36px',
              maxWidth: 1460,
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
              {activeSub.speakerBn}
            </div>
            <div
              style={{
                fontFamily: '"Noto Sans Bengali", sans-serif',
                fontSize: 40,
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

      {/* Closing Comment CTA Bar */}
      {scene.isOutro && (
        <div
          style={{
            position: 'absolute',
            bottom: 26,
            left: 0,
            right: 0,
            textAlign: 'center',
            fontFamily: '"Noto Sans Bengali", sans-serif',
            fontSize: 24,
            fontWeight: 700,
            color: '#F7D286',
            textShadow: '0 2px 10px rgba(0,0,0,0.9)',
          }}
        >
          গল্পটি ভালো লাগলে সাবস্ক্রাইব করুন ও কমেন্টে আপনার অনুভূতি জানান
        </div>
      )}
    </AbsoluteFill>
  );
};

export const PilotEpisode: React.FC<PilotEpisodeProps> = ({episodeTitleBn, scenes}) => {
  let offset = 0;
  return (
    <AbsoluteFill style={{backgroundColor: '#0E0D12'}}>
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
