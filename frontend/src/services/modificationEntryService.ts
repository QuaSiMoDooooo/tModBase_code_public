import { gqlRequest } from "@/services/config";

export type ModificationEntryItem = {
  mod_id: number;
  mod_name: string;
  mod_full_name: string;
  mod_reference: string;
  mod_category: string;
  mod_site: string;
};

export type ModificationEntryRow = {
  id: number;
  name: string;
  full_name: string;
  reference: string;
  category: string;
  site: string;
  name_html: string;
  categoryList: string[];
  siteList: string[];
};

type ModificationResp =
  | {
      __typename: "ModificationList";
      total_count: number;
      items: ModificationEntryItem[];
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const formatModName = (name: string) => {
  if (!name) return "";
  return String(name)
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

export const ModificationEntryService = {
  async fetchModificationEntries() {
    const query = `
      query {
        modification_entry {
          __typename
          ... on ModificationList {
            total_count
            items { mod_id mod_name mod_full_name mod_reference mod_category mod_site }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query });
    const data = res?.data?.modification_entry as ModificationResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    const rows: ModificationEntryRow[] = (data.items || []).map((it, idx) => {
      const name = String(it?.mod_name ?? "");
      const category = String(it?.mod_category ?? "");
      const site = String(it?.mod_site ?? "");
      return {
        id: Number(it?.mod_id ?? idx + 1),
        name,
        full_name: String(it?.mod_full_name ?? ""),
        reference: String(it?.mod_reference ?? ""),
        category,
        site,
        name_html: formatModName(name),
        categoryList: splitSemi(category),
        siteList: splitSemi(site),
      };
    });

    return rows;
  },

  formatExportRows(rows: ModificationEntryRow[]) {
    return rows.map((r) => ({
      name: r.name,
      full_name: r.full_name,
      reference: r.reference,
      category: r.category,
      site: r.site,
    }));
  },

  getOptionsFromRows(rows: ModificationEntryRow[]) {
    const cat = new Set<string>();
    const site = new Set<string>();
    for (const r of rows) {
      for (const c of r.categoryList) cat.add(c);
      for (const s of r.siteList) site.add(s);
    }
    return {
      category: Array.from(cat).sort((a, b) => a.localeCompare(b)),
      site: Array.from(site).sort((a, b) => a.localeCompare(b)),
    };
  },
};

