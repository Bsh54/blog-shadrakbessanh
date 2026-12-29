# blog.shadrakbessanh.me

Veille IA quotidienne de Shadrak Bessanh : chaque jour, un pipeline récupère les
nouveaux papiers arXiv, les classe selon une liste d'intérêts de recherche,
les résume en français et les publie sur le blog.

- Site : https://blog.shadrakbessanh.me
- Flux RSS : https://blog.shadrakbessanh.me/rss.xml
- Sitemap : https://blog.shadrakbessanh.me/sitemap-index.xml

## Ce que fait le dépôt

| Partie | Rôle |
| --- | --- |
| `src/` | Pipeline Python : récupération Supabase, BM25, embeddings, rerank, filtre LLM, sélection, génération des articles |
| `web/` | Site Astro (pages, composants, styles) |
| `scripts/` | Synchro des articles vers Astro, transformation éditoriale, ping SEO, cross-post |
| `docs/` | Markdown brut produit par le pipeline (source de vérité) |
| `config.yaml` | Profils d'intérêts, sources, seuils de sélection |
| `.github/workflows/daily.yml` | Exécution quotidienne à 18:30 UTC (19:30 Bénin) |

## Pipeline quotidien

1. **Récupération** : les papiers du jour sont lus depuis Supabase (BM25 + vecteurs).
2. **Rerank** : un modèle de rerank classe les candidats par requête.
3. **Filtre LLM** : chaque papier reçoit une note de pertinence, un TLDR français
   et quatre champs (motivation, méthode, résultat, conclusion).
4. **Sélection** : lecture approfondie (score élevé) et lecture rapide.
5. **Génération** : articles Markdown dans `docs/`, puis synchronisation vers
   `web/src/content/posts/`.
6. **Publication** : commit automatique, Vercel reconstruit le site, IndexNow et
   les pings de sitemap signalent les nouvelles URL.

## Lancer en local

```bash
pip install -r requirements.txt
cp .env.example .env   # renseigner les clés LLM
python src/main.py --fetch-days 2
```

Pour le site seul :

```bash
cd web
npm install
npm run dev
```

## Secrets GitHub Actions

| Secret | Usage |
| --- | --- |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, `DEEPSEEK_MODEL` | Filtre et résumés |
| `SUMMARY_API_KEY`, `SUMMARY_BASE_URL`, `SUMMARY_MODEL` | Chaîne de génération des articles |
| `DPR_EMBED_API_KEY` | Service d'embeddings (optionnel, clé publique par défaut) |

## Licence

MIT
