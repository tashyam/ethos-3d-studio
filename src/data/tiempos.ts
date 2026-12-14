export const FPS = 30;
export const TOTAL_FRAMES = 1500;
export const WORD_TIMINGS = [
  { word: "He", startFrame: 0, endFrame: 10 }
] as const;

export function frameAtWord(_targetWord: string, _occurrence = 1, fallback = 0): number {
  return fallback;
}
