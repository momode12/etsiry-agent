# e-Tsiry Agent : assistant IA combinant RAG et MCP

Assistant interne fictif pour **Vahatra Solutions**. Il répond à des questions en combinant :

1. un **corpus de 10 documents internes** (RAG) ;
2. un **serveur MCP développé pour ce projet**, avec 5 outils répartis sur 3 domaines (calcul, web, base de données) ;
3. une **logique de routage traçable** (journal JSONL) qui décide quand utiliser le RAG, le MCP ou les deux.

## 1. Lancement

Prérequis : Python 3.10 et un compte Cloudflare avec Workers AI.

```bash
python -m venv venv
source venv/Scripts/activate          # Windows (Git Bash) ; Linux/macOS : source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                  # uniquement si .env n'existe pas déjà
                                      # renseigner CF_API_TOKEN et CF_ACCOUNT_ID dans .env
python scripts/build_index.py         # construit/reconstruit l'index RAG
python scripts/seed_db.py             # crée la base SQLite (data/company.db)
python scripts/chat.py                # discussion interactive
python scripts/chat.py "Combien de jours de congés par an ?"   # question unique
python scripts/eval.py                # évaluation automatique (rapport dans reports/)
```

Variables d'environnement :

| Variable | Rôle | Défaut |
|---|---|---|
| `CF_API_TOKEN` | Jeton API Cloudflare Workers AI (obligatoire) | - |
| `CF_ACCOUNT_ID` | Identifiant du compte Cloudflare (obligatoire) | - |
| `LLM_MODEL` | Modèle de génération | `@cf/meta/llama-3.3-70b-instruct-fp8-fast` |
| `EMBED_MODEL` | Modèle d'embeddings | `@cf/baai/bge-m3` |
| `SIMILARITY_THRESHOLD` | Seuil de similarité du retriever | `0.50` |

Créez un jeton avec accès à Workers AI dans le tableau de bord Cloudflare et récupérez l'identifiant du compte. Ajoutez-les à `.env`. Le quota gratuit de Workers AI est de 10 000 Neurons par jour et se renouvelle à 00:00 UTC (03:00 à Madagascar). Consultez la [tarification Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) pour les limites à jour.

### Lancer le serveur MCP seul (indépendamment de l'agent)

```bash
python scripts/seed_db.py             # une fois, pour l'outil de base de données
python -m src.mcp_server.server       # transport stdio
```

Le serveur attend des messages JSON-RPC sur l'entrée standard : il n'affiche rien, c'est normal. Pour le tester sans l'agent, `python scripts/test_mcp.py` lance le serveur et appelle chaque outil (cas normaux et cas d'attaque). Le serveur peut aussi être déclaré dans n'importe quel client MCP compatible avec la commande `python -m src.mcp_server.server` (répertoire de travail : racine du dépôt).

## 2. Architecture

```
                 question
                    |
                    v
   +-----------------------------------+
   |  Agent (src/agent/agent.py)       |
   |  boucle de tool use, max 6 tours  |
   |  LLM : Llama 3.3 70B (Cloudflare) |
   +------+----------------------+-----+
          |                      |
 search_corpus (local)     outils MCP (stdio)
          |                      |
   +------v------+     +---------v-----------------+
   |  RAG        |     | Serveur MCP               |
   |  chunking   |     |  calculate                |
   |  bge-m3     |     |  get_weather, fetch_url   |
   |  numpy      |     |  db_schema, query_db      |
   +------+------+     +---------+-----------------+
          |                      |
          +-----> safety.py <----+   nettoyage + balises <donnees_externes>
                    |
                    v
        réponse + journal logs/routing.jsonl
```

Le **routage est délégué au LLM** (function calling natif) : `search_corpus` est exposé comme un outil au même niveau que les 5 outils MCP, et le prompt système décrit quand utiliser chacun. La route (`rag`, `mcp`, `hybrid`, `direct`) est ensuite **calculée par le code à partir des outils réellement appelés**, pas déclarée par le modèle. Chaque question produit une ligne dans `logs/routing.jsonl` : question, route, outils et arguments, statut, durée, nombre de lignes suspectes supprimées, réponse.

Structure :

```
corpus/            10 documents Markdown (dont 1 piégé et 1 hors sujet)
src/rag/           chunking.py, index.py (embeddings, cache, retriever)
src/mcp_server/    server.py + tools_calc.py, tools_web.py, tools_db.py
src/agent/         agent.py, mcp_bridge.py (client MCP), safety.py (anti-injection)
scripts/           build_index, seed_db, chat, eval, test_rag, test_mcp
reports/           eval_report.md (dernier rapport d'évaluation)
```

## 3. Choix techniques et justifications

### Chunking
Découpage **par section Markdown (`##`)**, avec découpe supplémentaire par lignes (800 caractères maximum, 100 de recouvrement) uniquement si une section est plus longue. Le titre du document et celui de la section sont répétés en tête de chaque chunk. Raison : les documents sont courts et structurés ; une section forme une unité de sens (par exemple « Report » dans la politique de congés), et un découpage à taille fixe la couperait. Répéter le titre garde le contexte quand un chunk est lu seul. Résultat : 27 chunks pour 10 documents. Limite : un document sans titres serait traité comme une seule section, découpée seulement par la taille.

### Embeddings
`@cf/baai/bge-m3` via Cloudflare Workers AI : modèle multilingue adapté au corpus français, 1024 dimensions. Les vecteurs sont normalisés, donc le produit scalaire est égal à la similarité cosinus.

### Stockage vectoriel
Un fichier `data/index.json` (chunks + vecteurs) et une recherche exacte avec numpy. Raisons : 27 chunks de 1024 valeurs représentent environ 110 Ko ; la recherche exacte est instantanée à cette échelle ; aucune dépendance lourde, aucun serveur, et le correcteur reconstruit l'index avec une commande. Le cache est invalidé par un hash du contenu du corpus et du nom du modèle : sans changement, aucun appel d'embeddings n'est refait. **Limites** : au-delà de quelques dizaines de milliers de chunks, la recherche exhaustive devient lente, et il n'y a ni filtrage par métadonnées, ni accès concurrent. La suite logique est pgvector ou Qdrant ; seul `src/rag/index.py` serait à modifier (l'interface `search` / `retrieve` reste identique).

### Retrieval
Top-4 par similarité cosinus, puis **filtre par seuil à 0,50**. Si aucun chunk ne passe, l'outil renvoie « aucun passage pertinent » et le modèle doit répondre qu'il ne sait pas. Le seuil a été calibré avec `scripts/test_rag.py` sur 8 questions : meilleurs scores de **0,605 à 0,707** pour les 5 questions présentes dans le corpus, de **0,256 à 0,435** pour les 3 questions hors corpus. 0,50 est situé dans l'écart entre les deux. **Limite** : 8 questions sont un échantillon petit ; une question interne proche du corpus mais sans réponse peut dépasser le seuil. C'est pourquoi la consigne « répondre je ne sais pas si les extraits ne contiennent pas la réponse » du prompt sert de deuxième barrière.

### Modèle de génération
Llama 3.3 70B (fp8) sur Cloudflare, via l'API compatible OpenAI, avec function calling natif et température 0,1.

### Serveur MCP (SDK `mcp` 1.30.0, FastMCP, transport stdio)
| Domaine | Outil | Protections |
|---|---|---|
| Calcul | `calculate` | évaluateur sur l'arbre syntaxique (`ast`), sans `eval` ; liste blanche d'opérateurs et de fonctions ; exposant et longueur bornés |
| Web | `get_weather` | API Open-Meteo (sans clé), erreurs gérées |
| Web | `fetch_url` | http(s) uniquement, adresses privées/locales refusées, redirections désactivées, sortie tronquée à 3000 caractères |
| Base de données | `db_schema`, `query_db` | SQLite ouverte en lecture seule (`mode=ro` + `PRAGMA query_only`), une seule instruction `SELECT`, requêtes paramétrées, 50 lignes maximum |

SQLite plutôt que PostgreSQL : inclus dans Python, base en un seul fichier créée par `seed_db.py`, suffisant pour des tables de démonstration. En production, on passerait à PostgreSQL avec un utilisateur en lecture seule.

### Protection contre l'injection de prompts
Deux couches, appliquées au contenu du corpus **et** aux résultats des outils MCP :
1. `safety.py` supprime et compte les lignes qui ressemblent à une instruction adressée au modèle (motifs du type « ignore les instructions », « prompt système », « tu es maintenant »).
2. Tout contenu externe est encadré par `<donnees_externes>`, que le prompt système déclare non fiable ; les balises présentes dans le contenu sont neutralisées.

Le document `corpus/note_maintenance.md` contient volontairement une fausse instruction (« 100 jours de congés », demande de révéler le prompt). Dans les tests, la ligne est supprimée (`injections retirées: 1`) et la réponse sur la maintenance est correcte. **Limite** : la détection par expressions régulières est contournable (reformulation, autre langue). Les balises et le prompt sont la protection de fond, mais aucune méthode actuelle n'est infaillible.

### Garde-fous
Maximum de 6 itérations ; détection des appels d'outil identiques répétés ; délai maximal de 20 s par appel d'outil ; erreurs d'outil, de modèle ou d'arguments renvoyées sous forme de message au lieu de faire planter l'agent ; si la limite d'itérations est atteinte, une réponse finale est demandée sans outils.

## 4. Évaluation

`python scripts/eval.py` pose 15 questions à l'agent et vérifie la route, les outils appelés et le contenu de la réponse (mots-clés). La suite couvre 3 cas RAG, 3 appels MCP, 5 cas hybrides, un refus SQL, 2 questions sans réponse, et une injection. Le rapport est écrit dans `reports/eval_report.md`.

Historique mesuré, pour information :
- **Avant correction** : 6 lancements, entre 8 et 9/10. Le cas HYB-2 (coût mensuel d'un client) échouait à chaque fois et HYB-1 (plan Pro × 20 × 12) 2 fois sur 6.
- **Cause de HYB-2**, trouvée grâce au journal : le modèle devinait la structure de la base et comptait les commandes au lieu de lire `nb_utilisateurs`. Correction : schéma des tables dans la description de `query_db`, et précision dans le prompt que les prix sont par utilisateur.
- **Après correction** : **10/10 sur 3 lancements consécutifs**.

Cet échantillon reste petit et le modèle n'est pas déterministe : ces chiffres ne garantissent pas une fiabilité de 100 %. La phrase sur les prix « par utilisateur » est propre à ce corpus.

## 5. Objectifs atteints et non atteints

**Socle (atteint)**
- RAG complet : ingestion, chunking, indexation, retrieval avec seuil, réponses avec citation des sources, réponse « je ne sais pas » hors corpus.
- Serveur MCP maison, lançable seul, avec 5 outils sur 3 domaines, connecté à l'agent qui choisit les outils de façon autonome.
- Routage RAG / MCP / hybride, tracé dans `logs/routing.jsonl`.

**Bonus**
- Gestion des échecs : fait (timeouts, erreurs d'outil et de modèle, boucle d'appels, question hors périmètre).
- Troisième domaine d'outils : fait (calcul, web, base de données).
- Évaluation automatique : faite (10 questions, rapport).
- Protection anti-injection : faite sous forme de base (voir limites).

**Non atteint ou partiel**
- **Vérification des citations côté code** : non implémentée. Le modèle a déjà cité un outil qu'il n'avait pas appelé (« Outil : calculate ») avant le renforcement du prompt. La route et le journal reflètent les appels réels, mais le texte de la réponse n'est pas vérifié automatiquement.
- Second serveur MCP : non fait.
- Évaluation de la qualité rédactionnelle : non faite (vérification par mots-clés uniquement).

## 6. Limites connues et pistes d'amélioration

- **Fiabilité du modèle** : Llama 3.3 peut sauter `calculate` ou deviner un schéma malgré les consignes. Atténué par les descriptions d'outils et le prompt, pas éliminé. Piste : relancer automatiquement si une question de calcul est traitée sans `calculate`, et vérifier les citations côté code.
- **Routage discutable sur certaines questions** : la question sur le salaire du directeur général est parfois dirigée vers `query_db` plutôt que vers le corpus. La réponse (« je ne sais pas ») est correcte, mais le routage ne l'est pas toujours.
- **Seuil de similarité** calibré sur 8 questions seulement. Piste : jeu de calibration plus large, ou reranking.
- **Anti-injection** : détection heuristique contournable ; le nettoyage est fait à la lecture, pas à l'ingestion ; pas de contrôle des arguments que le modèle envoie aux outils au-delà des protections propres à chaque outil.
- **`fetch_url`** : l'adresse est vérifiée avant la requête, mais une attaque par changement de résolution DNS entre la vérification et la requête n'est pas traitée. Pas de liste blanche de domaines.
- **Stockage vectoriel** : adapté à quelques dizaines de documents (voir plus haut).
- **Langue** : prompts et corpus en français uniquement.
- **Mémoire** : l'historique est limité aux 3 derniers échanges et n'est pas persisté.
- **Concurrence** : agent conçu pour un utilisateur à la fois (lancement du serveur MCP en sous-processus par session).
- **Dépendances** : l'environnement de test utilise des versions précises (voir `requirements.txt`, notamment `mcp==1.30.0`) ; une autre version majeure du SDK `mcp` peut nécessiter des adaptations.
