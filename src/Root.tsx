import React from 'react';
import { Composition } from 'remotion';
import {
  ChecklistEpisodePack,
  DEFAULT_CHECKLIST_EPISODE,
  DEFAULT_EXAM_DRILL_EPISODE,
  DEFAULT_EXPLAINER_EPISODE,
  DEFAULT_LANGUAGE_EPISODE,
  DEFAULT_SHORT_VIDEO,
  DEFAULT_SOCIAL_SLIDE,
  ExamDrillEpisodePack,
  ExplainerEpisodePack,
  LanguageEpisodePack,
  ShortVideoPack,
} from './data/types';
import { LanguageVideo, getLanguageTotalFrames } from './components/LanguageVideo';
import { LanguageThumbnail } from './components/LanguageThumbnail';
import { ChecklistVideo, getChecklistTotalFrames } from './components/ChecklistVideo';
import { ChecklistThumbnail } from './components/ChecklistThumbnail';
import { ExplainerVideo, getExplainerTotalFrames } from './components/ExplainerVideo';
import { ExplainerThumbnail } from './components/ExplainerThumbnail';
import { ShareCard } from './components/ShareCard';
import { SocialSlide } from './components/SocialSlide';
import { ExamDrillVideo, getExamDrillTotalFrames } from './components/ExamDrillVideo';
import { ExamDrillThumbnail } from './components/ExamDrillThumbnail';
import { ShortVideo9x16, getShortVideoTotalFrames } from './components/ShortVideo9x16';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="LanguageVideo"
        component={LanguageVideo as React.FC<any>}
        durationInFrames={getLanguageTotalFrames(DEFAULT_LANGUAGE_EPISODE)}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_LANGUAGE_EPISODE as any}
        calculateMetadata={async ({ props }) => {
          const ep = props?.episodeNumber ? (props as unknown as LanguageEpisodePack) : DEFAULT_LANGUAGE_EPISODE;
          return { durationInFrames: getLanguageTotalFrames(ep) };
        }}
      />
      <Composition
        id="LanguageThumbnail"
        component={LanguageThumbnail as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_LANGUAGE_EPISODE as any}
      />

      <Composition
        id="ChecklistVideo"
        component={ChecklistVideo as React.FC<any>}
        durationInFrames={getChecklistTotalFrames(DEFAULT_CHECKLIST_EPISODE)}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_CHECKLIST_EPISODE as any}
        calculateMetadata={async ({ props }) => {
          const ep = props?.episodeNumber ? (props as unknown as ChecklistEpisodePack) : DEFAULT_CHECKLIST_EPISODE;
          return { durationInFrames: getChecklistTotalFrames(ep) };
        }}
      />
      <Composition
        id="ChecklistThumbnail"
        component={ChecklistThumbnail as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_CHECKLIST_EPISODE as any}
      />

      <Composition
        id="ExplainerVideo"
        component={ExplainerVideo as React.FC<any>}
        durationInFrames={getExplainerTotalFrames(DEFAULT_EXPLAINER_EPISODE)}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_EXPLAINER_EPISODE as any}
        calculateMetadata={async ({ props }) => {
          const ep = props?.episodeNumber ? (props as unknown as ExplainerEpisodePack) : DEFAULT_EXPLAINER_EPISODE;
          return { durationInFrames: getExplainerTotalFrames(ep) };
        }}
      />
      <Composition
        id="ExplainerThumbnail"
        component={ExplainerThumbnail as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_EXPLAINER_EPISODE as any}
      />
      <Composition
        id="SocialShareCard"
        component={ShareCard as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1200}
        height={630}
        defaultProps={DEFAULT_EXPLAINER_EPISODE as any}
      />
      <Composition
        id="SocialSlideIG4x5"
        component={SocialSlide as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1080}
        height={1350}
        defaultProps={DEFAULT_SOCIAL_SLIDE as any}
      />
      <Composition
        id="SocialSlideIG3x4"
        component={SocialSlide as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1080}
        height={1440}
        defaultProps={DEFAULT_SOCIAL_SLIDE as any}
      />
      <Composition
        id="SocialSlideFB1x1"
        component={SocialSlide as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1080}
        height={1080}
        defaultProps={DEFAULT_SOCIAL_SLIDE as any}
      />
      <Composition
        id="ExamDrillVideo"
        component={ExamDrillVideo as React.FC<any>}
        durationInFrames={getExamDrillTotalFrames(DEFAULT_EXAM_DRILL_EPISODE)}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_EXAM_DRILL_EPISODE as any}
        calculateMetadata={async ({ props }) => {
          const ep = props?.episodeNumber
            ? (props as unknown as ExamDrillEpisodePack)
            : DEFAULT_EXAM_DRILL_EPISODE;
          return { durationInFrames: getExamDrillTotalFrames(ep) };
        }}
      />
      <Composition
        id="ExamDrillThumbnail"
        component={ExamDrillThumbnail as React.FC<any>}
        durationInFrames={1}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_EXAM_DRILL_EPISODE as any}
      />
      <Composition
        id="ShortVideo9x16"
        component={ShortVideo9x16 as React.FC<any>}
        durationInFrames={getShortVideoTotalFrames(DEFAULT_SHORT_VIDEO)}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_SHORT_VIDEO as any}
        calculateMetadata={async ({ props }) => {
          const ep = props?.hookHeadline ? (props as unknown as ShortVideoPack) : DEFAULT_SHORT_VIDEO;
          return { durationInFrames: getShortVideoTotalFrames(ep) };
        }}
      />
    </>
  );
};
