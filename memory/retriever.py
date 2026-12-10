# memory/retriever.py
from memory.embedder import Embedder
from memory.chroma_store import ChromaStore
from rank_bm25 import BM25Okapi
import re

class Retriever:
    def __init__(self):
        self.embedder = Embedder()
        self.store    = ChromaStore()

    def _tokenize(self, text: str) -> list:
        return re.findall(r'\w+', text.lower())

    def _rewrite_query(self, query: str) -> str:
        expansions = {
            'adhar'   : 'aadhaar aadhar identity',
            'aadhaar' : 'aadhaar aadhar adhar identity',
            'pan'     : 'pan card permanent account number',
            'llr'     : 'llr driving licence license',
            'driving' : 'driving licence license llr transport',
            'resume'  : 'resume cv curriculum vitae profile',
            'rohan'   : 'rohan muddasani rohan karthik school',
            'karthik' : 'karthik indukuri karthik varma friend',
            'shreya'  : 'shreya school friend birthday',
            'srikanth': 'srikanth nnv srikanth school friend',
            'inter'   : 'intermediate second year memo certificate',
            '10th'    : '10th tenth ssc memo marksheet certificate',
            'voter'   : 'voter id election card identity',
            'income'  : 'income certificate salary proof',
            'caste'   : 'caste community certificate bc',
            'tc'      : 'transfer certificate school leaving',
            'bday'    : 'birthday born date anniversary',
            'pic'     : 'photo picture image photograph',
            'mail'    : 'email gmail inbox message',
            'college' : 'iare college university degree ecm',
            'school'  : 'school education study class',
            'screenshot': 'screenshot screen capture image text',
        }
        expanded = query.lower()
        for kw, expansion in expansions.items():
            if kw in expanded:
                expanded += ' ' + expansion
        return expanded

    def _get_filter(self, query: str) -> dict:
        q = query.lower()
        if any(x in q for x in ['screenshot', 'screen shot', 'capture']):
            return {"type": {"$eq": "screenshot"}}
        if any(x in q for x in ['birthday', 'phone', 'contact',
                                  'friend', 'family', 'who is',
                                  'who are', 'mother', 'father',
                                  'sister', 'brother', 'uncle']):
            return {"type": {"$eq": "contact"}}
        if any(x in q for x in ['email', 'mail', 'inbox',
                                  'gmail', 'internship', 'job']):
            return {"type": {"$eq": "email"}}
        if any(x in q for x in ['photo', 'picture', 'image',
                                  'pic', 'face', 'photos of']):
            return {"type": {"$eq": "photo"}}
        if any(x in q for x in ['task', 'todo', 'deadline',
                                  'pending', 'reminder']):
            return {"type": {"$eq": "task"}}
        return None

    def _compress(self, doc: str, query: str) -> str:
        query_words = set(self._tokenize(query))
        sentences   = re.split(r'[.\n!?]', doc)
        relevant    = [
            s.strip() for s in sentences
            if any(w in s.lower() for w in query_words)
            and len(s.strip()) > 15
        ]
        if relevant:
            return ' '.join(relevant[:5])
        return doc[:400]

    def _get_citation(self, meta: dict) -> str:
        type_   = meta.get('type', '')
        source  = meta.get('source', '')
        if type_ == 'contact':
            return f"[contacts: {meta.get('name','')}]"
        if type_ == 'email':
            return f"[email: {meta.get('subject','')[:30]}]"
        if type_ == 'document':
            return f"[doc: {source}]"
        if type_ == 'photo':
            return f"[photo: {source}]"
        if type_ == 'screenshot':
            return f"[screenshot: {meta.get('filename','')}]"
        return f"[{type_}]"

    def search(self, query: str, n_results: int = 15) -> list:
        # Step 1 — query rewrite
        expanded = self._rewrite_query(query)

        # Step 2 — metadata filter
        filter_ = self._get_filter(query)

        # Step 3 — semantic search top 20
        vector = self.embedder.embed_single(expanded)
        try:
            if filter_:
                sem_results = self.store.collection.query(
                    query_embeddings=[vector],
                    n_results       =20,
                    where           =filter_
                )
            else:
                sem_results = self.store.query(vector, n_results=20)
        except:
            sem_results = self.store.query(vector, n_results=20)

        docs  = sem_results.get("documents", [[]])[0]
        metas = sem_results.get("metadatas", [[]])[0]

        if not docs:
            return []

        # Step 4 — BM25 rerank
        tokenized   = [self._tokenize(d) for d in docs]
        bm25        = BM25Okapi(tokenized)
        tokens      = self._tokenize(expanded)
        bm25_scores = bm25.get_scores(tokens)

        sem_scores = list(range(len(docs), 0, -1))
        combined   = []
        for i, (doc, meta) in enumerate(zip(docs, metas)):
            score = (0.4 * sem_scores[i]) + (0.6 * bm25_scores[i])
            combined.append((doc, meta, score))

        combined.sort(key=lambda x: x[2], reverse=True)

        # Step 5 — top 8 + compress + citation
        top = combined[:8]
        return [
            {
                "text"    : self._compress(doc, query),
                "metadata": meta,
                "score"   : score,
                "citation": self._get_citation(meta)
            }
            for doc, meta, score in top
        ]

    def add_to_memory(self, chunks: list, metadatas: list, ids: list):
        embeddings = self.embedder.embed(chunks)
        self.store.add(
            documents = chunks,
            embeddings= embeddings,
            metadatas = metadatas,
            ids       = ids
        )