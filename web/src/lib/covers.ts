// Map a post's tags to a cover gradient class and a short label.
// Tags coming from the pipeline look like "query:rag", "keyword:rag",
// or plain tag names. We normalize and pick the first meaningful one.

const TAG_COVERS: Record<string, { className: string; label: string }> = {
  rag: { className: 'cv-rag', label: 'Retrieval' },
  retrieval: { className: 'cv-rag', label: 'Retrieval' },
  'information-retrieval': { className: 'cv-rag', label: 'Retrieval' },
  search: { className: 'cv-rag', label: 'Retrieval' },
  agents: { className: 'cv-agents', label: 'Agents' },
  agent: { className: 'cv-agents', label: 'Agents' },
  'multi-agent': { className: 'cv-agents', label: 'Agents' },
  speech: { className: 'cv-speech', label: 'Speech' },
  audio: { className: 'cv-speech', label: 'Speech' },
  asr: { className: 'cv-speech', label: 'Speech' },
  vision: { className: 'cv-vision', label: 'Vision' },
  multimodal: { className: 'cv-vision', label: 'Vision' },
  safety: { className: 'cv-safety', label: 'Safety' },
  alignment: { className: 'cv-safety', label: 'Safety' },
  eff: { className: 'cv-eff', label: 'Efficiency' },
  efficiency: { className: 'cv-eff', label: 'Efficiency' },
  quantization: { className: 'cv-eff', label: 'Efficiency' },
  did: { className: 'cv-did', label: 'Digital ID' },
  'digital-identity': { className: 'cv-did', label: 'Digital ID' },
  identity: { className: 'cv-did', label: 'Digital ID' },
  llm: { className: 'cv-llm', label: 'LLM' },
  'large-language-models': { className: 'cv-llm', label: 'LLM' },
  reason: { className: 'cv-reason', label: 'Reasoning' },
  reasoning: { className: 'cv-reason', label: 'Reasoning' },
  code: { className: 'cv-code', label: 'Code' },
  coding: { className: 'cv-code', label: 'Code' },
  impact: { className: 'cv-impact', label: 'Impact' },
  africa: { className: 'cv-afr', label: 'AI for Africa' },
  benin: { className: 'cv-afr', label: 'AI for Africa' },
  fon: { className: 'cv-afr', label: 'AI for Africa' },
  nawiri: { className: 'cv-afr', label: 'AI for Africa' },
  'afr-ai': { className: 'cv-afr', label: 'AI for Africa' },
  'nlp-lr': { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  'low-resource': { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  'african-languages-nlp': { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  'african languages nlp': { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  multilingual: { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  nlp: { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  translation: { className: 'cv-nlp-lr', label: 'Low-resource NLP' },
  fintech: { className: 'cv-impact', label: 'Impact' },
  blockchain: { className: 'cv-impact', label: 'Impact' },
  about: { className: 'cv-impact', label: 'Impact' },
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
  return { className: 'cv-reading', label: 'Reading' };
}

export function primaryTagLabel(tags: string[] | undefined): string {
  return coverFor(tags).label;
}
