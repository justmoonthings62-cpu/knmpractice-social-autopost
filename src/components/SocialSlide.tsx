import React, { useEffect, useState } from 'react';
import { AbsoluteFill, Img, continueRender, delayRender, staticFile, useVideoConfig } from 'remotion';
import type { SocialSlideProps } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';

const FONT_DISPLAY = "'Lexend', system-ui, sans-serif";
const FONT_BODY = "'Lexend', system-ui, sans-serif";

let fontsLoadedPromise: Promise<void> | null = null;
function ensureSocialFontsLoaded(): Promise<void> {
  if (fontsLoadedPromise) return fontsLoadedPromise;
  fontsLoadedPromise = (async () => {
    try {
      const lexendFace = new FontFace(
        'Lexend',
        `url(${staticFile('fonts/Lexend.ttf')}) format('truetype')`,
        { weight: '300 800' },
      );
      const loadedLexend = await lexendFace.load();
      document.fonts.add(loadedLexend);
      await document.fonts.ready;
    } catch {
      // Fall back gracefully if fonts fail to load in headless mode
    }
  })();
  return fontsLoadedPromise;
}

interface MinimalSkin {
  bg: string;
  surface: string;
  ink: string;
  muted: string;
  accent: string;
  accentInk: string;
  hairline: string;
  isDark: boolean;
}

const SKINS: Record<string, MinimalSkin> = {
  // Soft Lavender Mist (Primary Default)
  dutch_poster: {
    bg: '#F5F3FF',
    surface: '#FFFFFF',
    ink: '#1E1B4B',
    muted: '#5B5482',
    accent: '#7C3AED',
    accentInk: '#FFFFFF',
    hairline: 'rgba(124,58,237,0.15)',
    isDark: false,
  },
  // Rich Royal Violet (Full-bleed Bold Lavender)
  street_sign: {
    bg: '#4C1D95',
    surface: 'rgba(255,255,255,0.12)',
    ink: '#FFFFFF',
    muted: '#DDD6FE',
    accent: '#F5D0FE',
    accentInk: '#3B0764',
    hairline: 'rgba(255,255,255,0.18)',
    isDark: true,
  },
  // Velvety Midnight Plum (Dark Lavender)
  editorial_dark: {
    bg: '#17112B',
    surface: '#231A3F',
    ink: '#F5F3FF',
    muted: '#C4B5FD',
    accent: '#C084FC',
    accentInk: '#17112B',
    hairline: 'rgba(196,181,253,0.16)',
    isDark: true,
  },
  // Warm Blush Lilac Cream
  warm_magazine: {
    bg: '#FAF5FF',
    surface: '#FFFFFF',
    ink: '#2E1065',
    muted: '#6B5B8A',
    accent: '#9333EA',
    accentInk: '#FFFFFF',
    hairline: 'rgba(147,51,234,0.14)',
    isDark: false,
  },
};

function pickSkin(slide: SocialSlideProps): MinimalSkin {
  if (slide.visualStyle && SKINS[slide.visualStyle]) return SKINS[slide.visualStyle];
  if (slide.theme === 'dark') return SKINS.editorial_dark;
  const order = ['dutch_poster', 'editorial_dark', 'street_sign', 'warm_magazine'];
  return SKINS[order[Math.max(0, (slide.episodeNumber || 1) - 1) % order.length]];
}

const SlideInner: React.FC<{ slide: SocialSlideProps }> = ({ slide }) => {
  const [fontHandle] = useState(() => delayRender('Loading OFL display & body fonts'));
  useEffect(() => {
    ensureSocialFontsLoaded().finally(() => continueRender(fontHandle));
  }, [fontHandle]);

  const theme = useEditorialTheme();
  const { height } = useVideoConfig();
  const isSquare = height <= 1100;
  const skin = pickSkin(slide);
  const hasBgPhoto = Boolean(slide.bgImageSrc);
  const padY = isSquare ? 68 : 84;
  const padX = 72;
  const ink = hasBgPhoto ? '#FFFFFF' : skin.ink;
  const muted = hasBgPhoto ? 'rgba(255,255,255,0.78)' : skin.muted;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: skin.bg,
        fontFamily: FONT_BODY,
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Subtle 10px Top Accent Strip (clean brand signature, zero clutter) */}
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 10, backgroundColor: skin.accent, zIndex: 4 }} />

      {/* Optional CC0 / Personal Photo Background */}
      {hasBgPhoto && slide.bgImageSrc && (
        <>
          <Img
            src={staticFile(slide.bgImageSrc)}
            style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover' }}
          />
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: 'linear-gradient(180deg, rgba(12,17,29,0.68) 0%, rgba(12,17,29,0.88) 100%)',
            }}
          />
        </>
      )}

      {/* Main Clean Container */}
      <div
        style={{
          position: 'relative',
          zIndex: 3,
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
          padding: `${padY}px ${padX}px`,
          height: '100%',
        }}
      >
        {/* CENTER: Vertically centered content (no header clutter) */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: isSquare ? 28 : 38 }}>
          {/* HERO STICKER ON COVER & CTA SLIDES */}
          {slide.stickerSrc && (slide.kind === 'cover' || slide.kind === 'cta') && (
            <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: -8 }}>
              <Img
                src={staticFile(slide.stickerSrc)}
                style={{
                  width: slide.kind === 'cover' ? (isSquare ? 220 : 280) : isSquare ? 190 : 230,
                  height: slide.kind === 'cover' ? (isSquare ? 220 : 280) : isSquare ? 190 : 230,
                  objectFit: 'contain',
                  transform: slide.kind === 'cover' ? 'rotate(-4deg)' : 'rotate(3deg)',
                }}
              />
            </div>
          )}

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 24,
            }}
          >
            <div style={{ flex: 1 }}>
              <div
                style={{
                  fontFamily: FONT_DISPLAY,
                  fontSize:
                    slide.kind === 'cover'
                      ? isSquare
                        ? 74
                        : 86
                      : slide.kind === 'cheatsheet'
                        ? isSquare
                          ? 50
                          : 58
                        : isSquare
                          ? 60
                          : 70,
                  fontWeight: 700,
                  color: ink,
                  lineHeight: 1.12,
                  letterSpacing: '-0.015em',
                }}
              >
                {slide.headline}
              </div>
              {slide.subheadline && (
                <div
                  style={{
                    fontSize: isSquare ? 34 : 42,
                    fontWeight: 600,
                    color: ink,
                    opacity: 0.78,
                    marginTop: 22,
                    lineHeight: 1.32,
                  }}
                >
                  {slide.subheadline}
                </div>
              )}
            </div>

            {/* COMPACT HERO STICKER FOR SINGLE-PHOTO CARDS (cheatsheet / didyouknow) */}
            {slide.stickerSrc && (slide.kind === 'cheatsheet' || slide.kind === 'didyouknow') && (
              <Img
                src={staticFile(slide.stickerSrc)}
                style={{
                  width: isSquare ? 145 : 175,
                  height: isSquare ? 145 : 175,
                  objectFit: 'contain',
                  flexShrink: 0,
                  transform: 'rotate(5deg)',
                }}
              />
            )}
          </div>

          {/* CHEAT SHEET: Clean Hairline List (Zero heavy borders or badges) */}
          {slide.kind === 'cheatsheet' && slide.rows && slide.rows.length > 0 && (
            <div
              style={{
                backgroundColor: skin.surface,
                borderRadius: 24,
                padding: isSquare ? '12px 32px' : '16px 36px',
                border: `1.5px solid ${skin.hairline}`,
              }}
            >
              {slide.rows.slice(0, isSquare ? 5 : 6).map((row, idx, arr) => (
                <div
                  key={idx}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '0.9fr 1.3fr',
                    alignItems: 'center',
                    gap: 24,
                    padding: isSquare ? '20px 0' : '24px 0',
                    borderBottom: idx < arr.length - 1 ? `1.5px solid ${skin.hairline}` : 'none',
                  }}
                >
                  <div style={{ fontSize: isSquare ? 28 : 32, fontWeight: 800, color: skin.accent }}>
                    {row.left}
                  </div>
                  <div style={{ fontSize: isSquare ? 26 : 29, fontWeight: 600, color: ink, lineHeight: 1.25 }}>
                    {row.right}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* DID YOU KNOW: Clean 2-Card Myth vs Reality Split */}
          {slide.kind === 'didyouknow' && (
            <>
              {slide.mythText && slide.realityText ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                  <div
                    style={{
                      padding: '28px 34px',
                      borderRadius: 22,
                      backgroundColor: skin.surface,
                      borderLeft: '8px solid #EF4444',
                    }}
                  >
                    <div style={{ fontSize: 20, fontWeight: 800, color: '#F87171', letterSpacing: '0.08em' }}>
                      COMMON MISTAKE
                    </div>
                    <div style={{ fontSize: 36, fontWeight: 800, color: ink, marginTop: 8 }}>
                      {slide.mythText}
                    </div>
                  </div>
                  <div
                    style={{
                      padding: '30px 34px',
                      borderRadius: 22,
                      backgroundColor: skin.surface,
                      borderLeft: '8px solid #10B981',
                    }}
                  >
                    <div style={{ fontSize: 20, fontWeight: 800, color: '#34D399', letterSpacing: '0.08em' }}>
                      DUTCH REALITY
                    </div>
                    <div style={{ fontSize: 40, fontWeight: 900, color: ink, marginTop: 8 }}>
                      {slide.realityText}
                    </div>
                  </div>
                </div>
              ) : (
                slide.heroFact && (
                  <div
                    style={{
                      padding: '34px 38px',
                      borderRadius: 24,
                      backgroundColor: skin.surface,
                      borderLeft: `8px solid ${skin.accent}`,
                      fontSize: isSquare ? 42 : 50,
                      fontWeight: 900,
                      color: ink,
                      lineHeight: 1.15,
                    }}
                  >
                    {slide.heroFact}
                  </div>
                )
              )}
            </>
          )}

          {/* CLEAN MOBILE-FIRST BODY COPY (ADHD-friendly Lexend, open spacing) */}
          {slide.body && slide.kind !== 'cheatsheet' && (
            <div
              style={{
                fontSize: isSquare ? 35 : 40,
                fontWeight: 400,
                color: ink,
                opacity: 0.90,
                lineHeight: 1.48,
                letterSpacing: '0.01em',
              }}
            >
              {slide.body}
            </div>
          )}

          {/* KEY TAKEAWAY CALLOUT (Fills vertical rhythm cleanly on point/cta slides) */}
          {slide.highlightBox && (slide.kind === 'point' || slide.kind === 'cta' || slide.kind === 'phrase') && (
            <div
              style={{
                padding: '28px 34px',
                borderRadius: 20,
                backgroundColor: skin.surface,
                borderLeft: `8px solid ${skin.accent}`,
                borderTop: `1.5px solid ${skin.hairline}`,
                borderRight: `1.5px solid ${skin.hairline}`,
                borderBottom: `1.5px solid ${skin.hairline}`,
                fontSize: isSquare ? 32 : 36,
                fontWeight: 800,
                color: ink,
                lineHeight: 1.32,
              }}
            >
              {slide.highlightBox}
            </div>
          )}

          {/* GRAMMAR ROLE CHIPS */}
          {slide.blocks && slide.blocks.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14 }}>
              {slide.blocks.slice(0, 6).map((b, idx) => {
                const rc = theme.roleColors[b.role] || theme.roleColors.OBJECT;
                return (
                  <div
                    key={idx}
                    style={{
                      padding: '12px 20px',
                      borderRadius: 14,
                      backgroundColor: rc.bg,
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 2,
                    }}
                  >
                    <span style={{ fontSize: 17, fontWeight: 800, color: rc.text }}>{b.role}</span>
                    <span style={{ fontSize: 28, fontWeight: 800, color: theme.ink }}>{b.target}</span>
                    <span style={{ fontSize: 21, fontWeight: 600, color: theme.inkSecondary }}>{b.gloss}</span>
                  </div>
                );
              })}
            </div>
          )}

          {/* EMBEDDED SVG DIAGRAM */}
          {slide.kind === 'diagram' && slide.svgSrc && (
            <div style={{ padding: 18, borderRadius: 22, backgroundColor: '#FFFFFF' }}>
              <Img src={staticFile(slide.svgSrc)} style={{ width: '100%', height: 'auto' }} />
            </div>
          )}

          {/* QUIZ OPTIONS (Mobile-first 36px) */}
          {slide.kind === 'quiz' && slide.options && slide.options.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              {slide.options.slice(0, 3).map((opt, idx) => (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 22,
                    padding: '28px 32px',
                    borderRadius: 20,
                    backgroundColor: skin.surface,
                    border: `1.5px solid ${skin.hairline}`,
                  }}
                >
                  <span style={{ fontSize: 36, fontWeight: 900, color: skin.accent }}>
                    {String.fromCharCode(65 + idx)}.
                  </span>
                  <span style={{ fontSize: 36, fontWeight: 700, color: ink, lineHeight: 1.25 }}>{opt}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* MINIMAL FOOTER: knmpractice.nl + clean action text (Mobile-first 32px) */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            paddingTop: 26,
            borderTop: `1.5px solid ${skin.hairline}`,
          }}
        >
          <span style={{ fontFamily: FONT_BODY, fontSize: 32, fontWeight: 800, color: ink, letterSpacing: '-0.01em' }}>
            {slide.websiteUrl || 'knmpractice.nl'}
          </span>
          {slide.totalSlides > 1 && slide.slideIndex < slide.totalSlides && (
            <span style={{ fontSize: 30, fontWeight: 800, color: skin.accent }}>
              Swipe →
            </span>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const SocialSlide: React.FC<SocialSlideProps> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber || 1}>
    <SlideInner slide={props} />
  </EditorialThemeProvider>
);
