/** Knowledge base types (FR-802). They mirror backend/apps/knowledge/serializers.py. */

export interface KnowledgeSource {
  slug: string;
  title: string;
  publisher: string;
  url: string;
  licence: string;
  approved_at: string | null;
}

export interface KnowledgeHit {
  source_id: string;
  chunk_id: string;
  text: string;
  licence: string;
  url: string;
  matched_terms: string[];
}
