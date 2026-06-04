import { gqlRequest } from "@/services/config";

export type LcmsRow = {
  index: number;
  ID: string;
  species: string;
  condition_stress: string;
  strain_cell_line: string;
  method: string;
  pmid: string;
  change_trna_modification: string;
  change_protein: string;
};

type LcmsGqlItem = {
  index: number;
  ID?: string;
  species?: string;
  condition_stress?: string;
  strain_cell_line?: string;
  method?: string;
  pmid?: string;
  change_trna_modification?: string;
  change_protein?: string;
};

type LcmsGqlResponse =
  | {
      __typename: "LCMSList";
      total_count: number;
      has_more: boolean;
      items: LcmsGqlItem[];
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const toStr = (val: unknown) => (val == null ? "" : String(val));

export const DynamicsService = {
  async getLcms(params?: { limit?: number; offset?: number }): Promise<{ items: LcmsRow[]; totalCount: number; hasMore: boolean }> {
    const limit = params?.limit ?? 50;
    const offset = params?.offset ?? 0;

    const query = `
      query GetLcms($limit: Int!, $offset: Int!) {
        all_lcms(page: { limit: $limit, offset: $offset }) {
          __typename
          ... on LCMSList {
            total_count
            has_more
            items {
              index
              ID
              species
              condition_stress
              strain_cell_line
              method
              pmid
              change_trna_modification
              change_protein
            }
          }
          ... on ErrorMessage {
            message
            code
          }
        }
      }
    `;

    const res: any = await gqlRequest({ query, variables: { limit, offset } });
    const data = res?.data?.all_lcms as LcmsGqlResponse | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    const items: LcmsRow[] = (Array.isArray(data.items) ? data.items : []).map((it) => ({
      index: Number(it.index ?? 0),
      ID: toStr(it.ID),
      species: toStr(it.species),
      condition_stress: toStr(it.condition_stress),
      strain_cell_line: toStr(it.strain_cell_line),
      method: toStr(it.method),
      pmid: toStr(it.pmid),
      change_trna_modification: toStr(it.change_trna_modification),
      change_protein: toStr(it.change_protein),
    }));

    return { items, totalCount: data.total_count ?? 0, hasMore: !!data.has_more };
  },
};

