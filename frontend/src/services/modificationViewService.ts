import { gqlRequest } from "@/services/config";
import { TrnaEntryService } from "@/services/trnaEntryService";

export type RelatedEnzymeRow = {
  id: number;
  enz_name: string;
  category: string;
  type: string;
  position: string;
  uniprot: string;
  full_name: string;
  substrate: string;
};

export type ModificationSummary = {
  mod_id: number;
  mod_name: string;
  mod_full_name: string;
  mod_category: string;
  mod_reference: string;
  mod_site: string;
  mod_PubChem: string;
  mod_related_enzyme_human: string;
};

export type ModomicsRow = Record<string, any> & {
  id: number;
  name: string;
  species: string;
  modified_sequence: string;
};

type ModSummaryResp =
  | {
      __typename: "ModificationSummaryList";
      total_count: number;
      items: Array<Partial<ModificationSummary>>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type RelatedEnzResp =
  | {
      __typename: "RelatedEnzymeList";
      total_count: number;
      items: Array<any>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type ModomicsNameResp =
  | {
      __typename: "ModomicsNameList";
      total_count: number;
      has_more: boolean;
      items: Array<any>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const formatModHtml = (text: string) => {
  if (!text) return "";
  return String(text)
    .replace(/[0-9]+/g, "<sup>$&</sup>")
    .replace(/,<sup>([0-9]+)<\/sup>/g, (_m, p1) => `<sub>${p1}</sub>`)
    .replaceAll("Y", "Ψ")
    .replaceAll("tau", "τ");
};

const splitSemi = (value: string) =>
  String(value || "")
    .split(";")
    .map((s) => s.trim())
    .filter(Boolean);

const isModCell = (value: unknown) => {
  const v = String(value ?? "").trim();
  if (!v) return false;
  if (v === "-") return false;
  if (v === "A" || v === "C" || v === "G" || v === "U") return false;
  return true;
};

export const ModificationViewService = {
  formatModHtml,
  splitSemi,
  isModCell,

  async fetchModificationSummary(name: string): Promise<ModificationSummary | null> {
    const query = `
      query GetModSummary($name: String!) {
        modification_summary(name: $name) {
          __typename
          ... on ModificationSummaryList {
            total_count
            items {
              mod_id
              mod_name
              mod_full_name
              mod_category
              mod_reference
              mod_site
              mod_PubChem
              mod_related_enzyme_human
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name } });
    const data = res?.data?.modification_summary as ModSummaryResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    const first = data.items?.[0];
    if (!first) return null;
    return {
      mod_id: Number(first.mod_id ?? 0),
      mod_name: String(first.mod_name ?? ""),
      mod_full_name: String(first.mod_full_name ?? ""),
      mod_category: String(first.mod_category ?? ""),
      mod_reference: String(first.mod_reference ?? ""),
      mod_site: String(first.mod_site ?? ""),
      mod_PubChem: String(first.mod_PubChem ?? ""),
      mod_related_enzyme_human: String(first.mod_related_enzyme_human ?? ""),
    };
  },

  async fetchRelatedEnzymes(name: string): Promise<RelatedEnzymeRow[]> {
    const query = `
      query GetRelated($name: String!) {
        related_enzymes(name: $name) {
          __typename
          ... on RelatedEnzymeList {
            total_count
            items {
              id
              enz_name
              full_name
              category
              type
              position
              uniprot
              substrate
              modification_name
            }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name } });
    const data = res?.data?.related_enzymes as RelatedEnzResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    return (data.items || []).map((it: any, i: number) => ({
      id: Number(it?.id ?? i + 1),
      enz_name: String(it?.enz_name ?? ""),
      full_name: String(it?.full_name ?? ""),
      category: String(it?.category ?? ""),
      type: String(it?.type ?? ""),
      position: String(it?.position ?? ""),
      uniprot: String(it?.uniprot ?? ""),
      substrate: String(it?.substrate ?? ""),
    }));
  },

  async fetchModomicsByName(name: string): Promise<ModomicsRow[]> {
    const dynamicFields = TrnaEntryService.getModomicsColumns()
      .slice(1)
      .map((x) => x.field);
    const fieldList = ["id", "name", "species", "modified_sequence", ...dynamicFields].join(" ");
    const query = `
      query GetModomicsByName($name: String!, $page: PaginationInput) {
        modomics_name(name: $name, page: $page) {
          __typename
          ... on ModomicsNameList {
            total_count
            has_more
            items { ${fieldList} }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const pageSize = 200;
    const allRows: ModomicsRow[] = [];
    let offset = 0;
    let totalCount = 0;

    while (true) {
      const res: any = await gqlRequest({ query, variables: { name, page: { limit: pageSize, offset } } });
      const data = res?.data?.modomics_name as ModomicsNameResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      totalCount = Number(data.total_count || 0);
      const items = data.items || [];
      for (const it of items) {
        const row: ModomicsRow = {
          id: Number(it?.id ?? 0),
          name: String(it?.name ?? ""),
          species: String(it?.species ?? ""),
          modified_sequence: String(it?.modified_sequence ?? ""),
        };

        const keys = ["name", "modified_sequence", ...dynamicFields];
        for (const k of keys) {
          const v = it?.[k] ?? "";
          row[k] = v;
          const raw = String(v ?? "");
          row[`${k}_html`] = raw.startsWith("tRNA") ? raw : formatModHtml(raw);
        }
        allRows.push(row);
      }

      offset += items.length;
      const hasMore = Boolean(data.has_more);
      if (!hasMore) break;
      if (items.length === 0) break;
      if (totalCount > 0 && offset >= totalCount) break;
    }

    return allRows;
  },
};

