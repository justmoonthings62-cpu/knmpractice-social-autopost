import React from 'react';
import { useEditorialTheme } from '../theme/ThemeContext';

export interface StagePill {
  id: string;
  label: string;
}

export const ChapterRail: React.FC<{
  seriesTitle: string;
  episodeBadge: string;
  stages: StagePill[];
  activeStageId: string;
}> = ({ seriesTitle, episodeBadge, stages, activeStageId }) => {
  const theme = useEditorialTheme();
  const activeIdx = Math.max(0, stages.findIndex((s) => s.id === activeStageId));

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '24px 64px 16px 64px',
        borderBottom: `2px solid ${theme.border}`,
        backgroundColor: theme.cardElevated,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
        <span
          style={{
            padding: '8px 18px',
            borderRadius: 999,
            backgroundColor: theme.accent,
            color: theme.onAccent,
            fontSize: 24,
            fontWeight: 800,
            letterSpacing: '0.04em',
          }}
        >
          {episodeBadge}
        </span>
        <span style={{ fontSize: 26, fontWeight: 700, color: theme.ink }}>{seriesTitle}</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        {stages.map((st, idx) => {
          const isActive = st.id === activeStageId;
          const isDone = idx < activeIdx;
          return (
            <div
              key={st.id}
              style={{
                padding: '8px 18px',
                borderRadius: 999,
                fontSize: 24,
                fontWeight: isActive ? 800 : 600,
                backgroundColor: isActive
                  ? theme.accentSoft
                  : isDone
                    ? theme.successSoft
                    : theme.cardSubtle,
                color: isActive ? theme.accent : isDone ? theme.success : theme.inkMuted,
                border: isActive ? `2px solid ${theme.accent}` : `1.5px solid transparent`,
              }}
            >
              {st.label}
            </div>
          );
        })}
      </div>
    </div>
  );
};
