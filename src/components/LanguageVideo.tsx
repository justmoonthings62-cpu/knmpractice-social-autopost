import React from 'react';
import { AbsoluteFill, Series, useCurrentFrame } from 'remotion';
import type { LanguageEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { ChapterRail } from './ChapterRail';
import { SvgIcon } from './SvgIcon';
import {
  CircularTimer,
  DiagramCard,
  FONT_SANS,
  KaraokeSentence,
  SafeAudio,
  SafeSfx,
} from './SharedPrimitives';

export function getLanguageTotalFrames(ep: LanguageEpisodePack): number {
  const s = ep.soundBridges.reduce((a, b) => a + b.explainAudio.frames + b.slowAudio.frames + b.normalAudio.frames, 0);
  const p = ep.phrases.reduce((a, b) => a + b.introAudio.frames + b.slowAudio.frames + b.normalAudio.frames, 0);
  const m = ep.visualMaps.reduce((a, b) => a + b.explainAudio.frames, 0);
  const d = ep.dialogue.reduce((a, b) => a + b.audio.frames, 0);
  const c = ep.challenges.reduce((a, b) => a + b.promptAudio.frames + b.thinkFrames + b.answerAudio.frames, 0);
  return ep.introAudio.frames + s + p + m + d + c + ep.culturalTip.tipAudio.frames + ep.outroAudio.frames;
}

function resolveStage(ep: LanguageEpisodePack, f: number): string {
  let c = ep.introAudio.frames;
  if (f < c) return 'intro';
  c += ep.soundBridges.reduce((a, b) => a + b.explainAudio.frames + b.slowAudio.frames + b.normalAudio.frames, 0);
  if (f < c) return 'sounds';
  c += ep.phrases.reduce((a, b) => a + b.introAudio.frames + b.slowAudio.frames + b.normalAudio.frames, 0);
  if (f < c) return 'phrases';
  c += ep.visualMaps.reduce((a, b) => a + b.explainAudio.frames, 0);
  if (f < c) return 'map';
  c += ep.dialogue.reduce((a, b) => a + b.audio.frames, 0);
  if (f < c) return 'dialogue';
  c += ep.challenges.reduce((a, b) => a + b.promptAudio.frames + b.thinkFrames + b.answerAudio.frames, 0);
  if (f < c) return 'challenge';
  return 'tip';
}

const LanguageInner: React.FC<{ ep: LanguageEpisodePack }> = ({ ep }) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const activeStage = resolveStage(ep, frame);
  const stages = [
    { id: 'intro', label: ep.uiLabels.stageIntro },
    { id: 'sounds', label: ep.uiLabels.stageSounds },
    { id: 'phrases', label: ep.uiLabels.stagePhrases },
    { id: 'map', label: ep.uiLabels.stageMap },
    { id: 'dialogue', label: ep.uiLabels.stageDialogue },
    { id: 'challenge', label: ep.uiLabels.stageChallenge },
    { id: 'tip', label: ep.uiLabels.stageTip },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, display: 'flex', flexDirection: 'column' }}>
      <ChapterRail
        seriesTitle={ep.seriesTitle}
        episodeBadge={`EP ${String(ep.episodeNumber).padStart(2, '0')} · ${ep.level}`}
        stages={stages}
        activeStageId={activeStage}
      />

      <div style={{ flex: 1, position: 'relative' }}>
        <Series>
          {/* INTRO */}
          <Series.Sequence durationInFrames={ep.introAudio.frames}>
            <SafeAudio clip={ep.introAudio} />
            <SafeSfx src={ep.sfx?.introSting} volume={0.28} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', height: '100%', gap: 28 }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.accent }}>{ep.moduleName}</div>
              <div style={{ fontSize: 66, fontWeight: 900, color: theme.ink, lineHeight: 1.12 }}>{ep.title}</div>
              <div style={{ fontSize: 34, fontWeight: 500, color: theme.inkSecondary, maxWidth: 1400 }}>{ep.subtitle}</div>
            </div>
          </Series.Sequence>

          {/* SOUND BRIDGES */}
          {ep.soundBridges.map((sb, idx) => (
            <Series.Sequence
              key={`sb-${idx}`}
              durationInFrames={sb.explainAudio.frames + sb.slowAudio.frames + sb.normalAudio.frames}
            >
              <Series>
                {[
                  { clip: sb.explainAudio, badge: 'SOUND BRIDGE', active: false },
                  { clip: sb.slowAudio, badge: ep.uiLabels.slowLabel, active: true },
                  { clip: sb.normalAudio, badge: ep.uiLabels.normalLabel, active: true },
                ].map((sub, sIdx) => (
                  <Series.Sequence key={sIdx} durationInFrames={sub.clip.frames}>
                    <SafeAudio clip={sub.clip} />
                    <div style={{ padding: '48px 72px 140px 72px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
                      <div style={{ display: 'flex', gap: 24, alignItems: 'center' }}>
                        <span style={{ padding: '10px 22px', borderRadius: 999, backgroundColor: theme.accentSoft, color: theme.accent, fontSize: 26, fontWeight: 800 }}>
                          {sub.badge}
                        </span>
                        <span style={{ fontSize: 28, fontWeight: 700, color: theme.inkMuted }}>
                          {sb.sourceAnchor} ({sb.sourceExample}) → {sb.targetSound}
                        </span>
                      </div>
                      <div style={{ padding: 40, borderRadius: 28, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}` }}>
                        <KaraokeSentence text={sb.exampleTarget} totalFrames={sub.clip.frames} active={sub.active} />
                        <div style={{ fontSize: 32, fontWeight: 600, color: theme.inkSecondary, marginTop: 18 }}>
                          {sb.exampleSource}
                        </div>
                      </div>
                      <div style={{ fontSize: 30, fontWeight: 600, color: theme.inkSecondary }}>{sb.bridgeTip}</div>
                    </div>
                  </Series.Sequence>
                ))}
              </Series>
            </Series.Sequence>
          ))}

          {/* PHRASES WITH COLOR-CODED GRAMMAR BLOCKS */}
          {ep.phrases.map((ph) => (
            <Series.Sequence
              key={ph.id}
              durationInFrames={ph.introAudio.frames + ph.slowAudio.frames + ph.normalAudio.frames}
            >
              <Series>
                {[
                  { clip: ph.introAudio, badge: ph.category, active: false },
                  { clip: ph.slowAudio, badge: ep.uiLabels.slowLabel, active: true },
                  { clip: ph.normalAudio, badge: ep.uiLabels.normalLabel, active: true },
                ].map((sub, sIdx) => (
                  <Series.Sequence key={sIdx} durationInFrames={sub.clip.frames}>
                    <SafeAudio clip={sub.clip} />
                    <div style={{ padding: '36px 72px 140px 72px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 24, height: '100%' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
                        <SvgIcon name={ph.icon} size={34} color={theme.accent} />
                        <span style={{ fontSize: 26, fontWeight: 800, color: theme.accent }}>{sub.badge}</span>
                        {(ph.triggers || []).map((tr, tIdx) => (
                          <span key={tIdx} style={{ padding: '6px 16px', borderRadius: 999, backgroundColor: theme.secondarySoft, color: theme.secondaryAccent, fontSize: 24, fontWeight: 700 }}>
                            {tr.label}
                          </span>
                        ))}
                      </div>

                      <div style={{ padding: 36, borderRadius: 28, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}` }}>
                        <KaraokeSentence text={ph.targetText} totalFrames={sub.clip.frames} active={sub.active} />
                        <div style={{ fontSize: 34, fontWeight: 700, color: theme.inkSecondary, marginTop: 14 }}>{ph.sourceText}</div>
                        <div style={{ fontSize: 26, fontWeight: 500, color: theme.inkMuted, marginTop: 8 }}>
                          {ep.uiLabels.literalPrefix} {ph.literalGloss}
                        </div>
                      </div>

                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16 }}>
                        {ph.blocks.map((b, bIdx) => {
                          const rc = theme.roleColors[b.role] || theme.roleColors.OBJECT;
                          return (
                            <div
                              key={bIdx}
                              style={{
                                padding: '14px 22px',
                                borderRadius: 18,
                                backgroundColor: rc.bg,
                                border: `2px solid ${rc.border}`,
                                display: 'flex',
                                flexDirection: 'column',
                                gap: 4,
                              }}
                            >
                              <span style={{ fontSize: 20, fontWeight: 800, color: rc.text, letterSpacing: '0.06em' }}>{b.role}</span>
                              <span style={{ fontSize: 30, fontWeight: 800, color: theme.ink }}>{b.target}</span>
                              <span style={{ fontSize: 24, fontWeight: 600, color: theme.inkSecondary }}>{b.gloss}</span>
                            </div>
                          );
                        })}
                      </div>

                      <div style={{ fontSize: 28, fontWeight: 600, color: theme.inkSecondary }}>💡 {ph.grammarTip}</div>
                    </div>
                  </Series.Sequence>
                ))}
              </Series>
            </Series.Sequence>
          ))}

          {/* VISUAL MAPS */}
          {ep.visualMaps.map((vm) => (
            <Series.Sequence key={vm.id} durationInFrames={vm.explainAudio.frames}>
              <SafeAudio clip={vm.explainAudio} />
              <DiagramCard eyebrow={vm.eyebrow} title={vm.title} caption={vm.caption} svgSrc={vm.svgSrc} />
            </Series.Sequence>
          ))}

          {/* CHAT-STYLE DIALOGUE */}
          {ep.dialogue.map((turn, idx) => (
            <Series.Sequence key={`dlg-${idx}`} durationInFrames={turn.audio.frames}>
              <SafeAudio clip={turn.audio} />
              <div style={{ padding: '36px 72px 140px 72px', display: 'flex', flexDirection: 'column', gap: 22, height: '100%' }}>
                <div>
                  <div style={{ fontSize: 26, fontWeight: 800, color: theme.accent }}>{ep.dialogueTitle}</div>
                  <div style={{ fontSize: 26, color: theme.inkMuted }}>{ep.dialogueSetting}</div>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 18, flex: 1, justifyContent: 'center' }}>
                  {ep.dialogue.slice(Math.max(0, idx - 2), idx + 1).map((item, visibleIdx, arr) => {
                    const isCurrent = visibleIdx === arr.length - 1;
                    const alignEnd = item.side === 'right';
                    return (
                      <div
                        key={visibleIdx}
                        style={{
                          alignSelf: alignEnd ? 'flex-end' : 'flex-start',
                          maxWidth: '78%',
                          padding: '24px 32px',
                          borderRadius: 26,
                          backgroundColor: isCurrent ? theme.cardElevated : theme.cardSubtle,
                          border: `3px solid ${isCurrent ? theme.accent : theme.border}`,
                          opacity: isCurrent ? 1 : 0.65,
                        }}
                      >
                        <div style={{ fontSize: 24, fontWeight: 800, color: theme.accent, marginBottom: 8 }}>
                          {item.speaker} · {item.roleLabel}
                        </div>
                        <div style={{ fontSize: 40, fontWeight: 800, color: theme.ink }}>{item.targetText}</div>
                        <div style={{ fontSize: 28, fontWeight: 500, color: theme.inkSecondary, marginTop: 6 }}>{item.sourceText}</div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </Series.Sequence>
          ))}

          {/* ACTIVE RECALL CHALLENGES */}
          {ep.challenges.map((ch, idx) => (
            <Series.Sequence key={`ch-${idx}`} durationInFrames={ch.promptAudio.frames + ch.thinkFrames + ch.answerAudio.frames}>
              <Series>
                <Series.Sequence durationInFrames={ch.promptAudio.frames}>
                  <SafeAudio clip={ch.promptAudio} />
                  <div style={{ padding: '64px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
                    <div style={{ fontSize: 28, fontWeight: 800, color: theme.secondaryAccent }}>ACTIVE RECALL #{idx + 1}</div>
                    <div style={{ fontSize: 54, fontWeight: 900, color: theme.ink }}>{ch.promptSource}</div>
                    <div style={{ fontSize: 30, color: theme.inkMuted }}>Hint: {ch.hint}</div>
                  </div>
                </Series.Sequence>
                <Series.Sequence durationInFrames={ch.thinkFrames}>
                  <SafeSfx src={ep.sfx?.tick} volume={0.35} />
                  <div style={{ padding: '64px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 36, height: '100%' }}>
                    <div style={{ fontSize: 52, fontWeight: 900, color: theme.ink }}>{ch.promptSource}</div>
                    <CircularTimer totalFrames={ch.thinkFrames} label={ep.uiLabels.thinkPrompt} />
                  </div>
                </Series.Sequence>
                <Series.Sequence durationInFrames={ch.answerAudio.frames}>
                  <SafeAudio clip={ch.answerAudio} />
                  <SafeSfx src={ep.sfx?.chime} volume={0.32} />
                  <div style={{ padding: '64px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
                    <div style={{ fontSize: 28, fontWeight: 800, color: theme.success }}>✓ ANSWER</div>
                    <div style={{ padding: 40, borderRadius: 28, backgroundColor: theme.successSoft, border: `3px solid ${theme.success}`, fontSize: 56, fontWeight: 900, color: theme.ink }}>
                      {ch.answerTarget}
                    </div>
                  </div>
                </Series.Sequence>
              </Series>
            </Series.Sequence>
          ))}

          {/* CULTURAL TIP */}
          <Series.Sequence durationInFrames={ep.culturalTip.tipAudio.frames}>
            <SafeAudio clip={ep.culturalTip.tipAudio} />
            <div style={{ padding: '56px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.secondaryAccent }}>{ep.uiLabels.stageTip.toUpperCase()}</div>
              <div style={{ fontSize: 56, fontWeight: 900, color: theme.ink }}>{ep.culturalTip.title}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary, lineHeight: 1.4 }}>{ep.culturalTip.body}</div>
              <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '18px 32px', borderRadius: 20, backgroundColor: theme.darkPanel, color: theme.darkPanelInk, fontSize: 36, fontWeight: 800 }}>
                {ep.culturalTip.keyword} — {ep.culturalTip.meaning}
              </div>
            </div>
          </Series.Sequence>

          {/* OUTRO */}
          <Series.Sequence durationInFrames={ep.outroAudio.frames}>
            <SafeAudio clip={ep.outroAudio} />
            <div style={{ padding: '64px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 24, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.accent }}>LESSON COMPLETE</div>
              <div style={{ fontSize: 60, fontWeight: 900, color: theme.ink }}>{ep.seriesTitle}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>See you in Episode {ep.episodeNumber + 1}!</div>
            </div>
          </Series.Sequence>
        </Series>
      </div>
    </AbsoluteFill>
  );
};

export const LanguageVideo: React.FC<LanguageEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <LanguageInner ep={props} />
  </EditorialThemeProvider>
);
