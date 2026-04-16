export interface Packet {
  schema_version: string;
  ingredient: {
    inci_name: string;
    cas_number: string | null;
    common_names: string[];
    chemical_formula: string | null;
    ingredient_class: string | null;
  };
  coverage_scope: string[];
  research_metadata: {
    last_researched_at: string;
    claude_run: {
      model: string;
      session_id: string | null;
      prompt_version: string;
    };
  };
  sources: Source[];
  regulatory_entries: RegulatoryEntry[];
  safety_thresholds: SafetyThreshold[];
  byproducts: Byproduct[];
  evidence: Evidence;
}

export interface Source {
  id: string;
  source_type: string;
  title: string;
  url: string;
  publication_date: string | null;
  retrieved_at: string;
  authority_level: string;
  retrieval_method: string;
  verification_method?: string;
  source_specificity?: string;
}

export interface RegulatoryEntry {
  jurisdiction: string;
  status: string;
  max_concentration: number | null;
  conditions: string | null;
  assessment_date: string | null;
  source_id: string;
  support_origin?: string;
  support_specificity?: string;
  support_excerpt?: {
    excerpt_text: string;
    page_reference: string | null;
    extraction_method: string;
    excerpt_hash: string;
  } | null;
}

export interface SafetyThreshold {
  product_type: string;
  safe_concentration: number;
  threshold_source: string;
  threshold_date: string | null;
  source_id: string;
}

export interface Byproduct {
  byproduct_name: string;
  byproduct_cas: string | null;
  formation_process: string;
  typical_contamination_level: string | null;
  safety_threshold: number | null;
  detectable_on_label: boolean;
  source_id: string;
}

export interface Evidence {
  pubmed_pmids: string[];
  evidence_summary: string | null;
  evidence_quality: string;
  known_concerns: string[];
  known_benefits: string[];
}
