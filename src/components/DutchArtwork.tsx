import React from 'react';

export type ArtworkKind = 'canal' | 'clock' | 'health' | 'train' | 'bike' | 'megaphone';

export const DutchArtwork: React.FC<{
  kind?: ArtworkKind;
  accent: string;
  secondary: string;
  ink: string;
  opacity?: number;
}> = ({ kind = 'canal', accent, secondary, ink, opacity = 1 }) => {
  if (kind === 'canal') {
    // Iconic Dutch Canal House Skyline silhouette
    return (
      <svg width="1080" height="190" viewBox="0 0 1080 190" fill="none" style={{ opacity }}>
        <g fill={ink}>
          {/* House 1: Step gable */}
          <path d="M40 190V90H70V65H95V45H135V65H160V90H190V190H40Z" opacity="0.14" />
          {/* House 2: Bell gable */}
          <path d="M200 190V75C200 50 235 30 270 30C305 30 340 50 340 75V190H200Z" opacity="0.2" />
          {/* House 3: Neck gable (accent tinted) */}
          <path d="M352 190V85H382V42H462V85H492V190H352Z" fill={accent} opacity="0.22" />
          {/* House 4: Pointed gable */}
          <path d="M504 190V80L578 24L652 80V190H504Z" opacity="0.16" />
          {/* House 5: Wide step gable */}
          <path d="M664 190V92H696V66H728V44H788V66H820V92H852V190H664Z" fill={secondary} opacity="0.2" />
          {/* House 6: Tall narrow canal house */}
          <path d="M864 190V72L928 28L992 72V190H864Z" opacity="0.15" />
          <path d="M1002 190V95H1080V190H1002Z" opacity="0.12" />
        </g>
        {/* Warm lit Dutch windows */}
        <g fill={secondary} opacity="0.45">
          <rect x="82" y="108" width="22" height="32" rx="3" />
          <rect x="122" y="108" width="22" height="32" rx="3" />
          <rect x="242" y="96" width="24" height="36" rx="3" />
          <rect x="282" y="96" width="24" height="36" rx="3" />
          <rect x="400" y="100" width="24" height="36" rx="3" />
          <rect x="440" y="100" width="24" height="36" rx="3" />
          <rect x="556" y="104" width="22" height="34" rx="3" />
          <rect x="590" y="104" width="22" height="34" rx="3" />
          <rect x="734" y="106" width="24" height="34" rx="3" />
          <rect x="772" y="106" width="24" height="34" rx="3" />
          <rect x="910" y="98" width="24" height="36" rx="3" />
        </g>
      </svg>
    );
  }

  if (kind === 'clock') {
    // Expressive Dutch Clock showing 2:30 (Half Drie)
    return (
      <svg width="160" height="160" viewBox="0 0 160 160" fill="none" style={{ opacity }}>
        <circle cx="80" cy="80" r="70" fill={accent} opacity="0.16" />
        <circle cx="80" cy="80" r="58" fill="#FFFFFF" stroke={accent} strokeWidth="7" />
        <line x1="80" y1="30" x2="80" y2="40" stroke="#0F172A" strokeWidth="5" strokeLinecap="round" />
        <line x1="80" y1="120" x2="80" y2="130" stroke="#0F172A" strokeWidth="5" strokeLinecap="round" />
        <line x1="30" y1="80" x2="40" y2="80" stroke="#0F172A" strokeWidth="5" strokeLinecap="round" />
        <line x1="120" y1="80" x2="130" y2="80" stroke="#0F172A" strokeWidth="5" strokeLinecap="round" />
        {/* Hour hand pointing between 2 and 3 */}
        <line x1="80" y1="80" x2="112" y2="68" stroke="#0F172A" strokeWidth="7" strokeLinecap="round" />
        {/* Minute hand pointing to 6 (30) */}
        <line x1="80" y1="80" x2="80" y2="122" stroke={secondary} strokeWidth="6" strokeLinecap="round" />
        <circle cx="80" cy="80" r="7" fill={secondary} />
      </svg>
    );
  }

  if (kind === 'health') {
    return (
      <svg width="132" height="132" viewBox="0 0 132 132" fill="none" style={{ opacity }}>
        <rect x="10" y="10" width="112" height="112" rx="28" fill="#FFFFFF" opacity="0.18" />
        <rect x="52" y="28" width="28" height="76" rx="8" fill="#FFFFFF" />
        <rect x="28" y="52" width="76" height="28" rx="8" fill="#FFFFFF" />
      </svg>
    );
  }

  if (kind === 'train') {
    return (
      <svg width="144" height="120" viewBox="0 0 144 120" fill="none" style={{ opacity }}>
        <rect x="22" y="14" width="100" height="82" rx="20" fill="#FFC917" stroke="#003082" strokeWidth="6" />
        <rect x="36" y="28" width="72" height="32" rx="8" fill="#003082" />
        <circle cx="46" cy="78" r="7" fill="#003082" />
        <circle cx="98" cy="78" r="7" fill="#003082" />
        <line x1="34" y1="108" x2="110" y2="108" stroke="#FFC917" strokeWidth="6" strokeLinecap="round" />
      </svg>
    );
  }

  // Default bold Dutch Bike ('Fiets') emblem
  return (
    <svg width="150" height="110" viewBox="0 0 150 110" fill="none" style={{ opacity }}>
      <circle cx="38" cy="74" r="24" stroke={secondary} strokeWidth="7" />
      <circle cx="112" cy="74" r="24" stroke={secondary} strokeWidth="7" />
      <path d="M38 74L64 38H96L112 74M64 38L74 74H38" stroke="#FFFFFF" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" />
      <line x1="54" y1="30" x2="74" y2="30" stroke={secondary} strokeWidth="7" strokeLinecap="round" />
    </svg>
  );
};
