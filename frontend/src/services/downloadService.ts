import { gqlRequest } from "@/services/config";
import { exportToCSV } from "@/utils/export";

export type DatasetEntryRow = {
  id: number;
  gse: string;
  gsm: string;
  technology: string;
  species: string;
  sample: string;
  treatment: string;
  dataset: string;
  under_construction: number;
  srr: string;
};

type DatasetEntriesResp =
  | {
      __typename: "DatasetEntryList";
      total_count: number;
      items: Array<{
        id?: number;
        gse?: string;
        gsm?: string;
        technology?: string;
        species?: string;
        sample?: string;
        treatment?: string;
        dataset?: string;
        under_construction?: number;
        srr?: string;
      }>;
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type EntityRow = Record<string, any>;

type DatasetEntitiesResp =
  | {
      __typename: "EntityList";
      total_count: number;
      items: EntityRow[];
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type DatasetViewsResp =
  | {
      __typename: "EntityList";
      total_count: number;
      items: EntityRow[];
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type Hg38Resp =
  | {
      __typename: "HG38List";
      total_count: number;
      has_more: boolean;
      items: EntityRow[];
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

type Mm39Resp =
  | {
      __typename: "MM39List";
      total_count: number;
      has_more: boolean;
      items: EntityRow[];
      trace_id?: string;
    }
  | { __typename: "ErrorMessage"; message: string; code?: string };

const toCsvSafeRow = (row: any) => {
  if (!row || typeof row !== "object") return row;
  const out: Record<string, any> = {};
  for (const [k, v] of Object.entries(row)) {
    if (Array.isArray(v) || (v && typeof v === "object")) out[k] = JSON.stringify(v);
    else out[k] = v;
  }
  return out;
};

export const DownloadService = {
  async fetchDatasetEntries() {
    const query = `
      query GetDatasetEntries {
        all_dataset_entries {
          __typename
          ... on DatasetEntryList {
            trace_id
            total_count
            items {
              id
              gse
              gsm
              technology
              species
              sample
              treatment
              dataset
              under_construction
              srr
            }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const res: any = await gqlRequest({ query });
    const data = res?.data?.all_dataset_entries as DatasetEntriesResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    return (data.items || []).map((it, idx): DatasetEntryRow => {
      const id = Number(it?.id ?? idx + 1);
      return {
        id,
        gse: String(it?.gse ?? ""),
        gsm: String(it?.gsm ?? ""),
        technology: String(it?.technology ?? ""),
        species: String(it?.species ?? ""),
        sample: String(it?.sample ?? ""),
        treatment: String(it?.treatment ?? ""),
        dataset: String(it?.dataset ?? ""),
        under_construction: Number(it?.under_construction ?? 0),
        srr: String(it?.srr ?? ""),
      };
    });
  },

  async fetchDatasetEntities(dataset: string) {
    const query = `
      query GetDatasetEntities($ds: String!) {
        dataset_entities(dataset: $ds) {
          __typename
          ... on EntityList {
            total_count
            items {
              id
              name
              raw_name
              dataset
              modified_sequence
              cov
              stop
              mismatch
              per_mismatch
              seq
              total
              counts
              per_counts
              cov_ng
              stop_ng
              mismatch_ng
              per_mismatch_ng
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const res: any = await gqlRequest({ query, variables: { ds: dataset } });
    const data = res?.data?.dataset_entities as DatasetEntitiesResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return data.items || [];
  },

  async fetchAllDatasetViews() {
    const query = `
      query GetAllViews($page: PaginationInput) {
        all_dataset_views(page: $page) {
          __typename
          ... on EntityList {
            total_count
            items {
              id
              name
              raw_name
              dataset
              modified_sequence
              cov
              stop
              mismatch
              per_mismatch
              seq
              total
              counts
              per_counts
              cov_ng
              stop_ng
              mismatch_ng
              per_mismatch_ng
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 500;
    let offset = 0;
    let total = Infinity;
    const out: EntityRow[] = [];

    while (offset < total) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_dataset_views as DatasetViewsResp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      total = Number(data.total_count ?? 0);
      const items = data.items || [];
      out.push(...items);
      offset += items.length;
      if (items.length === 0) break;
    }
    return out;
  },

  async fetchAllHg38() {
    const query = `
      query GetHg38($page: PaginationInput) {
        all_hg38(page: $page) {
          __typename
          ... on HG38List {
            total_count
            has_more
            items {
              id
              name
              ID_db
              sequence
              sequence_db
              structure
              sequence_alignment
              comment
              raw_name
              species
              AA
              anticodon
              type
              variants
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 2000;
    let offset = 0;
    const out: EntityRow[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_hg38 as Hg38Resp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      out.push(...items);
      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }
    return out;
  },

  async fetchAllMm39() {
    const query = `
      query GetMm39($page: PaginationInput) {
        all_mm39(page: $page) {
          __typename
          ... on MM39List {
            total_count
            has_more
            items {
              id
              name
              sequence
              sequence_db
              structure
              sequence_alignment
              comment
              raw_name
              species
              AA
              anticodon
              type
              variants
            }
            trace_id
          }
          ... on ErrorMessage { message code }
        }
      }
    `;

    const limit = 2000;
    let offset = 0;
    const out: EntityRow[] = [];

    while (true) {
      const res: any = await gqlRequest({ query, variables: { page: { limit, offset } } });
      const data = res?.data?.all_mm39 as Mm39Resp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

      const items = data.items || [];
      out.push(...items);
      offset += items.length;
      if (!data.has_more) break;
      if (items.length === 0) break;
    }
    return out;
  },

  downloadCSV(rows: any[], fileName: string) {
    exportToCSV(rows.map(toCsvSafeRow), fileName);
  },
};

