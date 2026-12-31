import React from 'react';
import {Composition} from 'remotion';
import {BanglaScene, BanglaSceneProps} from './BanglaScene';
import defaultPropsData from './scene_props.json';

export const RemotionRoot: React.FC = () => {
  const props = defaultPropsData as unknown as BanglaSceneProps & {durationInFrames: number};
  return (
    <Composition
      id="BanglaTestScene"
      component={BanglaScene}
      durationInFrames={props.durationInFrames || 120}
      fps={24}
      width={1920}
      height={1080}
      defaultProps={{
        backgroundImage: props.backgroundImage,
        audioFile: props.audioFile,
        subtitleText: props.subtitleText,
        speakerNameBn: props.speakerNameBn,
        emotion: props.emotion,
        mouthCues: props.mouthCues,
      }}
    />
  );
};
