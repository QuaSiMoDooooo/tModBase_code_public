import { gqlRequest } from "@/services/config";
import { exportToCSV } from "@/utils/export";

export type EnzymeRow = {
  id: number;
  name: string;
  full_name: string;
  category: string;
  type: string;
  uniprot: string;
};

type EnzymeResp =
  | {
      __typename: "EnzymeList";
      total_count: number;
      items: Array<{ id?: number; enz_name?: string; full_name?: string; category?: string; type?: string; uniprot?: string }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

export const EnzymeEntryService = {
  async fetchEnzymes(): Promise<EnzymeRow[]> {
    const query = `
      query {
        all_enzymes {
          __typename
          ... on EnzymeList {
            total_count
            items { id enz_name full_name category type uniprot }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query });
    const data = res?.data?.all_enzymes as EnzymeResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return (data.items || []).map((it, idx) => ({
      id: Number(it?.id ?? idx + 1),
      name: String(it?.enz_name ?? ""),
      full_name: String(it?.full_name ?? ""),
      category: String(it?.category ?? ""),
      type: String(it?.type ?? ""),
      uniprot: String(it?.uniprot ?? ""),
    }));
  },

  downloadCSV(rows: EnzymeRow[], fileName = "tmodbase_enzyme.csv") {
    exportToCSV(
      rows.map((r) => ({ name: r.name, full_name: r.full_name, category: r.category, type: r.type, uniprot: r.uniprot })),
      fileName
    );
  },
};

