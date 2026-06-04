import { gqlRequest } from "@/services/config";

export type EnzymeSummary = {
  id: number;
  uniprot: string;
  enz_name: string;
  full_name: string;
  category: string;
  type: string;
};

export type RelatedModificationRow = {
  mod_id: number;
  mod_name: string;
  mod_name_html: string;
  mod_full_name: string;
  mod_category: string;
  substrate: string;
  position: string;
};

type EnzymeSummaryResp =
  | {
      __typename: "EnzymeSummaryList";
      total_count: number;
      items: Array<{
        id?: number;
        uniprot?: string;
        enz_name?: string;
        full_name?: string;
        category?: string;
        type?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type RelatedModsResp =
  | {
      __typename: "RelatedModificationList";
      total_count: number;
      items: Array<{
        mod_id?: number;
        mod_name?: string;
        mod_full_name?: string;
        mod_category?: string;
        substrate?: string;
        position?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

export const EnzymeViewService = {
  formatModHtml(name: string) {
    if (!name) return "";
    return String(name)
      .replace(/[0-9]+/g, "<sup>$&</sup>")
      .replace(/,<sup>([0-9]+)<\/sup>/g, (_m, p1) => `<sub>${p1}</sub>`)
      .replaceAll("Y", "Ψ")
      .replaceAll("tau", "τ");
  },

  splitSemi(value: string) {
    return String(value || "")
      .split(";")
      .map((s) => s.trim())
      .filter(Boolean);
  },

  async fetchEnzymeSummary(name: string): Promise<EnzymeSummary | null> {
    const query = `
      query GetEnzymeSummary($name: String!) {
        enzyme_summary(name: $name) {
          __typename
          ... on EnzymeSummaryList {
            total_count
            items { id uniprot enz_name full_name category type }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name } });
    const data = res?.data?.enzyme_summary as EnzymeSummaryResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    const it = data.items?.[0];
    if (!it) return null;
    return {
      id: Number(it.id ?? 0),
      uniprot: String(it.uniprot ?? ""),
      enz_name: String(it.enz_name ?? ""),
      full_name: String(it.full_name ?? ""),
      category: String(it.category ?? ""),
      type: String(it.type ?? ""),
    };
  },

  async fetchRelatedModifications(enzymeName: string): Promise<RelatedModificationRow[]> {
    const query = `
      query GetRelatedMods($name: String!) {
        related_modifications(name: $name) {
          __typename
          ... on RelatedModificationList {
            total_count
            items { mod_id mod_name mod_full_name mod_category substrate position }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { name: enzymeName } });
    const data = res?.data?.related_modifications as RelatedModsResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return (data.items || []).map((it, idx) => {
      const modName = String(it?.mod_name ?? "");
      return {
        mod_id: Number(it?.mod_id ?? idx + 1),
        mod_name: modName,
        mod_name_html: EnzymeViewService.formatModHtml(modName),
        mod_full_name: String(it?.mod_full_name ?? ""),
        mod_category: String(it?.mod_category ?? ""),
        substrate: String(it?.substrate ?? ""),
        position: String(it?.position ?? ""),
      };
    });
  },
};

