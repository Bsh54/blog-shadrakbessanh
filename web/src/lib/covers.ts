// Map a post's tags to a cover gradient class and a short label.
// Tags coming from the pipeline look like "query:rag", "keyword:rag",
// or plain tag names. We normalize and pick the first meaningful one.

const TAG_COVERS: Record<string, { className: string; label: string }> = {
  rag: { className: 'cv-rag', label: 'Retrieval' },
  agents: { className: 'cv-agents', label: 'Agents' },
  speech: { className: 'cv-speech', label: 'Speech' },
  vision: { className: 'cv-vision', label: 'Vision' },
  safety: { className: 'cv-safety', label: 'Safety' },
  eff: { className: 'cv-eff', label: 'Efficiency' },
  did: { className: 'cv-did', label: 'Digital ID' },
  llm: { className: 'cv-llm', label: 'LLM' },
  reason: { className: 'cv-reason', label: 'Reasoning' },
  code: { className: 'cv-code', label: 'Code' },
  impact: { className: 'cv-impact', label: 'Impact' },
  'afr-ai': { className: 'cv-afr', label: 'AI for Africa' },
  'nlp-lr': { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
};

function normalizeTag(raw: string): string {
  return raw
    .replace(/^query:/i, '')
    .replace(/^keyword:/i, '')
    .trim()
    .toLowerCase();
}

export function coverFor(tags: string[] | undefined): { className: string; label: string } {
  const list = tags ?? [];
  for (const raw of list) {
    const n = normalizeTag(raw);
    if (TAG_COVERS[n]) return TAG_COVERS[n];
  }
  return { className: 'cv-default', label: 'Reading' };
}

export function primaryTagLabel(tags: string[] | undefined): string {
  return coverFor(tags).label;
}
