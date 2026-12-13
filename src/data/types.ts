import type { GrammarRole, ThemeMode } from '../theme/ThemeContext';

export interface AudioClipSpec {
  src?: string;
  durationSec: number;
  frames: number;
}

export interface VisualTrigger {
  label: string;
  category: string;
  icon: string;
}

export interface SfxBundle {
  introSting?: string;
  whoosh?: string;
  chime?: string;
  tick?: string;
  ambient?: string;
}

/* ======================== 1. LANGUAGE COURSE ======================== */
export interface LanguageUiLabels {
  stageIntro: string;
  stageSounds: string;
  stagePhrases: string;
  stageMap: string;
  stageDialogue: string;
  stageChallenge: string;
  stageTip: string;
  slowLabel: string;
  normalLabel: string;
  literalPrefix: string;
  thinkPrompt: string;
}

export interface LanguageEpisodePack {
  template: 'language_course';
  seriesId: string;
  seriesTitle: string;
  episodeNumber: number;
  slug: string;
  level: string;
  moduleName: string;
  title: string;
  subtitle: string;
  thumbnailBadge: string;
  thumbnailPreviewTarget: string[];
  theme?: ThemeMode;
  uiLabels: LanguageUiLabels;
  introAudio: AudioClipSpec;
  outroAudio: AudioClipSpec;
  soundBridges: Array<{
    sourceAnchor: string;
    sourceExample: string;
    targetSound: string;
    bridgeTip: string;
    exampleTarget: string;
    exampleSource: string;
    explainAudio: AudioClipSpec;
    slowAudio: AudioClipSpec;
    normalAudio: AudioClipSpec;
  }>;
  phrases: Array<{
    id: string;
    category: string;
    sourceText: string;
    targetText: string;
    literalGloss: string;
    grammarTip: string;
    icon?: string;
    triggers?: VisualTrigger[];
    blocks: Array<{
      target: string;
      gloss: string;
      role: GrammarRole;
      focal?: boolean;
    }>;
    introAudio: AudioClipSpec;
    slowAudio: AudioClipSpec;
    normalAudio: AudioClipSpec;
  }>;
  visualMaps: Array<{
    id: string;
    eyebrow: string;
    title: string;
    caption: string;
    svgSrc: string;
    explainAudio: AudioClipSpec;
  }>;
  dialogueTitle: string;
  dialogueSetting: string;
  dialogue: Array<{
    speaker: string;
    side: 'left' | 'right';
    roleLabel: string;
    targetText: string;
    sourceText: string;
    icon?: string;
    triggers?: VisualTrigger[];
    audio: AudioClipSpec;
  }>;
  challenges: Array<{
    promptSource: string;
    hint: string;
    answerTarget: string;
    promptAudio: AudioClipSpec;
    thinkFrames: number;
    answerAudio: AudioClipSpec;
  }>;
  culturalTip: {
    title: string;
    body: string;
    keyword: string;
    meaning: string;
    tipAudio: AudioClipSpec;
  };
  sfx?: SfxBundle;
}

/* ======================== 2. CHECKLIST GUIDE ======================== */
export interface ChecklistEpisodePack {
  template: 'checklist_guide';
  seriesId: string;
  seriesTitle: string;
  episodeNumber: number;
  totalSteps: number;
  slug: string;
  phaseTitle: string;
  title: string;
  subtitle: string;
  deadline: string;
  guideUrl: string;
  theme?: ThemeMode;
  diagramSvg: string;
  diagramEyebrow: string;
  diagramTitle: string;
  diagramCaption: string;
  introAudio: AudioClipSpec;
  checklistAudio: AudioClipSpec;
  diagramAudio: AudioClipSpec;
  termsAudio: AudioClipSpec;
  outroAudio: AudioClipSpec;
  requirements: Array<{
    id: string;
    badge: string;
    icon: string;
    title: string;
    detail: string;
  }>;
  keyTerms: Array<{
    term: string;
    pronunciationTip: string;
    meaning: string;
    context: string;
  }>;
  quiz: {
    question: string;
    options: [string, string, string];
    correctIndex: number;
    explanation: string;
    thinkFrames: number;
    promptAudio: AudioClipSpec;
    answerAudio: AudioClipSpec;
  };
  sfx?: SfxBundle;
}

/* ======================== 3. GENERAL EXPLAINER ======================== */
export interface ExplainerEpisodePack {
  template: 'explainer';
  seriesId: string;
  seriesTitle: string;
  episodeNumber: number;
  slug: string;
  moduleName: string;
  title: string;
  subtitle: string;
  thumbnailBadge: string;
  hookStat: string;
  theme?: ThemeMode;
  hookAudio: AudioClipSpec;
  outroAudio: AudioClipSpec;
  concepts: Array<{
    id: string;
    tag: string;
    title: string;
    summary: string;
    highlight: string;
    icon?: string;
    triggers?: VisualTrigger[];
    audio: AudioClipSpec;
  }>;
  diagram: {
    eyebrow: string;
    title: string;
    caption: string;
    svgSrc: string;
    audio: AudioClipSpec;
  };
  examples: Array<{
    id: string;
    label: string;
    scenario: string;
    outcome: string;
    audio: AudioClipSpec;
  }>;
  quiz: {
    question: string;
    options: [string, string, string];
    correctIndex: number;
    explanation: string;
    thinkFrames: number;
    promptAudio: AudioClipSpec;
    answerAudio: AudioClipSpec;
  };
  takeaway: {
    headline: string;
    body: string;
    actionItem: string;
    audio: AudioClipSpec;
  };
  sfx?: SfxBundle;
}

/* ======================== 4. SOCIAL PHOTO / CAROUSEL SLIDE ======================== */
export type SocialSlideKind =
  | 'cover'
  | 'phrase'
  | 'point'
  | 'diagram'
  | 'quiz'
  | 'cta'
  | 'cheatsheet'
  | 'didyouknow';

export interface CheatSheetRow {
  left: string;
  right: string;
  tag?: string;
}

export interface SocialSlideProps {
  slideIndex: number;       // 1-based
  totalSlides: number;
  kind: SocialSlideKind;
  theme?: ThemeMode;
  episodeNumber?: number;
  brandHandle: string;      // e.g. "@knmpractice"
  websiteUrl?: string;      // e.g. "knmpractice.nl"
  seriesLabel: string;      // e.g. "DUTCH A0 · EP 01"
  badge: string;
  headline: string;
  subheadline?: string;
  body?: string;
  highlightBox?: string;
  footerCta?: string;
  icon?: string;
  svgSrc?: string;
  stickerSrc?: string;      // optional 3D die-cut PNG sticker in public/stickers/
  bgImageSrc?: string;      // optional local CC0/user photo in public/
  blocks?: Array<{
    target: string;
    gloss: string;
    role: GrammarRole;
  }>;
  options?: string[];       // for quiz slides
  rows?: CheatSheetRow[];   // for single-photo cheatsheet cards
  heroFact?: string;        // oversized focal word/stat for didyouknow cards
  visualStyle?: 'dutch_poster' | 'street_sign' | 'editorial_dark' | 'warm_magazine';
  artwork?: 'canal' | 'clock' | 'health' | 'train' | 'bike' | 'megaphone';
  mythText?: string;        // optional "What expats think" box
  realityText?: string;     // optional "Dutch reality" box
}

export const DEFAULT_SOCIAL_SLIDE: SocialSlideProps = {
  slideIndex: 1,
  totalSlides: 7,
  kind: 'cover',
  theme: 'light',
  episodeNumber: 1,
  brandHandle: '@knmpractice',
  seriesLabel: 'DUTCH FROM ZERO · EP 01',
  badge: 'SAVE THIS GUIDE',
  headline: '5 Everyday Dutch Phrases You Actually Need',
  subheadline: 'With clear word-order blocks and polite cultural tips.',
  footerCta: 'Swipe for Phrase #1 →',
  icon: 'sparkles',
};

/* ======================== 5. DUO INBURGERING A2 EXAM DRILL ======================== */
export type ExamDrillMode = 'lezen' | 'luisteren' | 'schrijven' | 'spreken';

export interface ExamDrillItem {
  id: string;
  label: string;
  contextNl: string;
  contextEn: string;
  questionNl: string;
  questionEn: string;
  options: string[];
  correctIndex: number;
  clueHighlight: string;
  modelAnswerNl: string;
  reusableFrame: string;
  trapWarning: string;
  promptAudio: AudioClipSpec;
  thinkFrames: number;
  answerAudio: AudioClipSpec;
  explainAudio: AudioClipSpec;
}

export interface ExamDrillEpisodePack {
  template: 'exam_drill';
  examMode: ExamDrillMode;
  seriesId: string;
  seriesTitle: string;
  episodeNumber: number;
  slug: string;
  moduleName: string;
  title: string;
  subtitle: string;
  thumbnailBadge: string;
  examTip: string;
  guideUrl: string;
  theme?: ThemeMode;
  introAudio: AudioClipSpec;
  outroAudio: AudioClipSpec;
  strategyDiagram: {
    eyebrow: string;
    title: string;
    caption: string;
    svgSrc: string;
    audio: AudioClipSpec;
  };
  drills: ExamDrillItem[];
  sfx?: SfxBundle;
}

/* ======================== 6. VERTICAL 9:16 SHORT / REEL / TIKTOK ======================== */
export interface ShortVideoPack {
  template: 'short_9x16';
  seriesTitle: string;
  episodeNumber: number;
  theme?: ThemeMode;
  brandHandle: string;
  ctaUrl: string;
  badge: string;
  hookHeadline: string;
  promptHeadline: string;
  promptSubtext?: string;
  options?: string[];
  correctIndex?: number;
  answerText: string;
  tipText: string;
  hookFrames: number;
  promptAudio: AudioClipSpec;
  thinkFrames: number;
  answerAudio: AudioClipSpec;
  sfx?: SfxBundle;
}

/* ======================== DEFAULT STUDIO PREVIEW DATA ======================== */
const SILENT: AudioClipSpec = { durationSec: 3, frames: 90 };

export const DEFAULT_LANGUAGE_EPISODE: LanguageEpisodePack = {
  template: 'language_course',
  seriesId: 'dutch_a0_en',
  seriesTitle: 'Dutch From Zero (A0)',
  episodeNumber: 1,
  slug: 'basic_dutch_greetings',
  level: 'A0',
  moduleName: 'Module 1',
  title: 'Basic Dutch Greetings & Key Sounds',
  subtitle: 'Master your first everyday Dutch phrases with visual word blocks.',
  thumbnailBadge: 'A0 BEGINNER LESSON',
  thumbnailPreviewTarget: ['Goedemorgen!', 'Ik spreek een beetje Nederlands.'],
  theme: 'light',
  uiLabels: {
    stageIntro: 'Intro',
    stageSounds: 'Sounds',
    stagePhrases: 'Phrases',
    stageMap: 'Map',
    stageDialogue: 'Dialogue',
    stageChallenge: 'Recall',
    stageTip: 'Culture Tip',
    slowLabel: 'Slow 0.76x',
    normalLabel: 'Natural 1.0x',
    literalPrefix: 'Literal:',
    thinkPrompt: 'Say it out loud...',
  },
  introAudio: SILENT,
  outroAudio: SILENT,
  soundBridges: [
    {
      sourceAnchor: 'Soft throaty H',
      sourceExample: 'loch / jamón',
      targetSound: 'G / CH',
      bridgeTip: 'Keep the sound smooth at the back of your throat.',
      exampleTarget: 'Goedemorgen, graag!',
      exampleSource: 'Good morning, gladly!',
      explainAudio: SILENT,
      slowAudio: SILENT,
      normalAudio: SILENT,
    },
  ],
  phrases: [
    {
      id: 'p_1',
      category: 'GREETING',
      sourceText: 'Good morning, I speak a little Dutch.',
      targetText: 'Goedemorgen, ik spreek een beetje Nederlands.',
      literalGloss: 'Good-morning, I speak a little Dutch.',
      grammarTip: 'The conjugated verb always sits in position 2.',
      icon: 'chat',
      blocks: [
        { target: 'Goedemorgen,', gloss: 'Good morning', role: 'TIME' },
        { target: 'ik', gloss: 'I', role: 'SUBJECT' },
        { target: 'spreek', gloss: 'speak', role: 'VERB', focal: true },
        { target: 'Nederlands.', gloss: 'Dutch', role: 'OBJECT', focal: true },
      ],
      introAudio: SILENT,
      slowAudio: SILENT,
      normalAudio: SILENT,
    },
  ],
  visualMaps: [],
  dialogueTitle: 'At a Coffee Bar',
  dialogueSetting: 'Ordering your first morning coffee',
  dialogue: [
    { speaker: 'Colette', side: 'left', roleLabel: 'Barista', targetText: 'Goedemorgen!', sourceText: 'Good morning!', audio: SILENT },
    { speaker: 'Maarten', side: 'right', roleLabel: 'Customer', targetText: 'Een koffie graag!', sourceText: 'A coffee please!', audio: SILENT },
  ],
  challenges: [
    {
      promptSource: 'Say: Good morning, I speak a little Dutch.',
      hint: 'Goedemorgen, ik spreek...',
      answerTarget: 'Goedemorgen, ik spreek een beetje Nederlands.',
      promptAudio: SILENT,
      thinkFrames: 150,
      answerAudio: SILENT,
    },
  ],
  culturalTip: {
    title: "Why 'Graag' Is Magic",
    body: "Adding 'graag' instantly turns any short request into warm, polite Dutch.",
    keyword: 'graag',
    meaning: 'gladly / please',
    tipAudio: SILENT,
  },
};

export const DEFAULT_CHECKLIST_EPISODE: ChecklistEpisodePack = {
  template: 'checklist_guide',
  seriesId: 'first_30_days_nl',
  seriesTitle: 'First 30 Days in the Netherlands',
  episodeNumber: 1,
  totalSteps: 10,
  slug: 'register_municipality_gemeente_brp',
  phaseTitle: 'Phase 1 · Urgent Registration',
  title: 'Register at your Municipality (Gemeente / BRP)',
  subtitle: 'Register within 5 days of arrival to receive your official BSN.',
  deadline: 'Within 5 days',
  guideUrl: 'knmpractice.nl/tools/first-30-days-nl-checklist',
  theme: 'light',
  diagramSvg: '',
  diagramEyebrow: 'WORKFLOW',
  diagramTitle: 'From Arrival to BSN',
  diagramCaption: 'Book early in major Dutch cities.',
  introAudio: SILENT,
  checklistAudio: SILENT,
  diagramAudio: SILENT,
  termsAudio: SILENT,
  outroAudio: SILENT,
  requirements: [
    { id: 'r1', badge: 'ID', icon: 'check', title: 'Valid Passport', detail: 'Original document required in person.' },
    { id: 'r2', badge: 'HOME', icon: 'map-pin', title: 'Rental Contract', detail: 'Signed huurcontract or landlord form.' },
  ],
  keyTerms: [
    { term: 'Gemeente', pronunciationTip: 'guh-MAYN-tuh', meaning: 'Municipality', context: 'Handles address registration.' },
  ],
  quiz: {
    question: 'Within how many days should you register at your municipality?',
    options: ['Within 5 days', 'Within 30 days', 'Within 90 days'],
    correctIndex: 0,
    explanation: 'Register within 5 days if staying longer than 4 months.',
    thinkFrames: 150,
    promptAudio: SILENT,
    answerAudio: SILENT,
  },
};

export const DEFAULT_EXPLAINER_EPISODE: ExplainerEpisodePack = {
  template: 'explainer',
  seriesId: 'general_explainer_demo',
  seriesTitle: 'Visual Explainers',
  episodeNumber: 1,
  slug: 'how_ai_agents_work_visually',
  moduleName: 'AI & Modern Tech',
  title: 'How AI Agents Work: Tools, Memory & Planning',
  subtitle: 'The 4-step perceive-plan-act-verify loop behind autonomous agents.',
  thumbnailBadge: 'VISUAL EXPLAINER',
  hookStat: 'LLM + Tools + Memory = Agent',
  theme: 'dark',
  hookAudio: SILENT,
  outroAudio: SILENT,
  concepts: [
    {
      id: 'c_1',
      tag: 'PILLAR 1',
      title: 'Reasoning & Planning',
      summary: 'Break large goals into small, testable steps.',
      highlight: 'Decompose → Execute → Verify',
      icon: 'sparkles',
      audio: SILENT,
    },
  ],
  diagram: {
    eyebrow: 'ARCHITECTURE',
    title: 'The 4-Stage Execution Loop',
    caption: 'Tool outputs feed directly back into the next decision.',
    svgSrc: '',
    audio: SILENT,
  },
  examples: [
    {
      id: 'ex_1',
      label: 'EXAMPLE 1',
      scenario: 'Automated Video Factory',
      outcome: 'Generates scripts, audio, diagrams, and 1080p MP4s automatically.',
      audio: SILENT,
    },
  ],
  quiz: {
    question: 'Which part lets an AI agent self-correct?',
    options: ['The Verification Loop', 'Static Text', 'Font Size'],
    correctIndex: 0,
    explanation: 'The verification loop inspects real outputs and fixes errors.',
    thinkFrames: 150,
    promptAudio: SILENT,
    answerAudio: SILENT,
  },
  takeaway: {
    headline: 'Reliability Comes From Verification',
    body: 'Always pair AI generation with fast, deterministic checks.',
    actionItem: 'Add one automated check to your workflow today.',
    audio: SILENT,
  },
};

export const DEFAULT_EXAM_DRILL_EPISODE: ExamDrillEpisodePack = {
  template: 'exam_drill',
  examMode: 'lezen',
  seriesId: 'inburgering_lezen_a2',
  seriesTitle: 'Inburgering A2 · Lezen',
  episodeNumber: 1,
  slug: 'lezen_a2_notices_and_emails',
  moduleName: 'Module 1 · Everyday Notices',
  title: 'DUO Lezen A2: Municipality Notices & Trap Words',
  subtitle: 'Spot exact clue words and beat classic DUO distractors.',
  thumbnailBadge: 'DUO LEZEN A2 DRILL',
  examTip: 'Read the question first, then scan for dates, times, and exception words.',
  guideUrl: 'knmpractice.nl',
  theme: 'light',
  introAudio: SILENT,
  outroAudio: SILENT,
  strategyDiagram: {
    eyebrow: 'LEZEN A2 STRATEGY',
    title: '4-Step Fast Reading Method',
    caption: 'Never translate every word — scan for the clue first.',
    svgSrc: '',
    audio: SILENT,
  },
  drills: [
    {
      id: 'drill_1',
      label: 'DRILL 1 · MUNICIPALITY NOTICE',
      contextNl: 'Op donderdag 14 mei is het gemeentehuis gesloten vanaf 12.00 uur. U kunt alleen online een afspraak maken.',
      contextEn: 'On Thursday May 14 city hall is closed from 12:00. You can only book an appointment online.',
      questionNl: 'Wat kunt u op 14 mei om 14.00 uur doen?',
      questionEn: 'What can you do on May 14 at 14:00?',
      options: ['Online een afspraak maken', 'Naar het gemeentehuis gaan', 'Uw paspoort ophalen'],
      correctIndex: 0,
      clueHighlight: 'gesloten vanaf 12.00 uur ... alleen online een afspraak maken',
      modelAnswerNl: 'Online een afspraak maken.',
      reusableFrame: 'gesloten vanaf [tijd] = closed starting at [time]',
      trapWarning: 'Trap: 14.00 is AFTER 12.00, so the desk is closed!',
      promptAudio: SILENT,
      thinkFrames: 150,
      answerAudio: SILENT,
      explainAudio: SILENT,
    },
  ],
};

export const DEFAULT_SHORT_VIDEO: ShortVideoPack = {
  template: 'short_9x16',
  seriesTitle: 'Inburgering A2 · Lezen',
  episodeNumber: 1,
  theme: 'dark',
  brandHandle: '@knmpractice',
  ctaUrl: 'knmpractice.nl',
  badge: 'DUO LEZEN A2 QUIZ',
  hookHeadline: 'Can You Beat This DUO A2 Reading Trap?',
  promptHeadline: 'Op donderdag is het gemeentehuis gesloten vanaf 12.00 uur.',
  promptSubtext: 'Wat kunt u om 14.00 uur doen?',
  options: ['Online afspraak maken', 'Naar het gemeentehuis gaan', 'Paspoort ophalen'],
  correctIndex: 0,
  answerText: 'Online een afspraak maken!',
  tipText: 'Trap: 14.00 is AFTER 12.00, so the desk is closed.',
  hookFrames: 60,
  promptAudio: SILENT,
  thinkFrames: 150,
  answerAudio: SILENT,
};
