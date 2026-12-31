import React from 'react';
import {Composition} from 'remotion';
import {BanglaScene, BanglaSceneProps} from './BanglaScene';
import {PilotEpisode, PilotEpisodeProps} from './PilotEpisode';
import defaultPropsData from './scene_props.json';
import pilotPropsData from './pilot_props.json';

export const RemotionRoot: React.FC = () => {
  const testProps = defaultPropsData as unknown as BanglaSceneProps & {durationInFrames: number};
  const pilotProps = pilotPropsData as unknown as PilotEpisodeProps & {totalDurationInFrames: number};

  return (
    <>
      <Composition
        id="BanglaTestScene"
        component={BanglaScene}
        durationInFrames={testProps.durationInFrames || 120}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{
          backgroundImage: testProps.backgroundImage,
          audioFile: testProps.audioFile,
          subtitleText: testProps.subtitleText,
          speakerNameBn: testProps.speakerNameBn,
          emotion: testProps.emotion,
          mouthCues: testProps.mouthCues,
        }}
      />
      <Composition
        id="PilotEpisode01"
        component={PilotEpisode}
        durationInFrames={pilotProps.totalDurationInFrames || 1440}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{
          episodeTitleBn: pilotProps.episodeTitleBn,
          scenes: pilotProps.scenes,
        }}
      />
    </>
  );
};
