import { gqlRequest } from "@/services/config";

export type TrnaSpecies = "Homo sapiens" | "Mus musculus" | "Saccharomyces cerevisiae";

export type TrnaEntryRow = {
  id: number;
  name: string;
  sequence?: string;
  AA?: string;
  anticodon?: string;
  type?: string;
  variants?: string;
  species?: string;
};

export type ModomicsRow = Record<string, any> & {
  id: number;
  name: string;
  species: string;
  modified_sequence?: string;
};

type GqlError = { __typename: "ErrorMessage"; message: string; code?: string };

type Hg38Resp = { __typename: "HG38List"; items: any[]; total_count: number; has_more?: boolean; trace_id?: string } | GqlError;
type Mm39Resp = { __typename: "MM39List"; items: any[]; total_count: number; has_more?: boolean; trace_id?: string } | GqlError;
type SceResp = { __typename: "SCEList"; items: any[]; total_count: number; has_more?: boolean; trace_id?: string } | GqlError;

type ModomicsResp =
  | { __typename: "ModomicsSpeciesList"; items: any[]; total_count: number; has_more?: boolean; trace_id?: string }
  | GqlError;

const compareName = (o: TrnaEntryRow, p: TrnaEntryRow) => {
  const a = o.name || "";
  const b = p.name || "";
  const hasMtA = a.includes("mt");
  const hasMtB = b.includes("mt");
  if (hasMtA && hasMtB) return a < b ? -1 : 1;
  if (hasMtA && !hasMtB) return 1;
  if (!hasMtA && hasMtB) return -1;
  return a < b ? -1 : 1;
};

const formatModHtml = (text: unknown) => {
  if (text === null || text === undefined) return "";
  const v = String(text);
  if (!v) return "";
  return v
    .replace(/[0-9]+/g, "<sup>$&</sup>")
    .replace(/,<sup>([0-9]+)<\/sup>/g, (_m, p1) => `<sub>${p1}</sub>`)
    .replaceAll("Y", "Ψ")
    .replaceAll("tau", "τ");
};

export const AMINO_ACID_OPTIONS = [
  "Phe",
  "Val",
  "Leu",
  "Ile",
  "Gln",
  "Met",
  "Trp",
  "Ala",
  "Asn",
  "Cys",
  "Tyr",
  "Ser",
  "Asp",
  "Lys",
  "Gly",
  "Arg",
  "His",
  "Glu",
  "Thr",
  "Pro",
  "iMet",
  "SeC",
];

export const ANTICODON_OPTIONS = [
  "GAA",
  "TAC",
  "TAA",
  "GAT",
  "TTG",
  "TCA",
  "TGC",
  "GTT",
  "GCA",
  "GTA",
  "TGA",
  "GTC",
  "TTT",
  "TCC",
  "TCG",
  "GTG",
  "GCT",
  "TAG",
  "TTC",
  "TGT",
  "TGG",
  "AGC",
  "CGC",
  "ACG",
  "CCG",
  "CCT",
  "TCT",
  "CTG",
  "CTC",
  "CCC",
  "GCC",
  "AAT",
  "TAT",
  "CAT",
  "AAG",
  "CAA",
  "CAG",
  "CTT",
  "AGG",
  "CGG",
  "AGA",
  "CGA",
  "AGT",
  "CGT",
  "CCA",
  "ATA",
  "AAC",
  "CAC",
];

const MODOMICS_FIELD_LABELS: Array<{ label: string; field: string }> = (() => {
  const fields: Array<{ label: string; field: string }> = [];
  fields.push({ label: "-1", field: "pos_neg_1" });
  for (let i = 1; i <= 17; i++) fields.push({ label: String(i), field: `pos_${i}` });
  fields.push({ label: "17a", field: "pos_17a" });
  fields.push({ label: "18", field: "pos_18" });
  fields.push({ label: "19", field: "pos_19" });
  fields.push({ label: "20", field: "pos_20" });
  fields.push({ label: "20a", field: "pos_20a" });
  fields.push({ label: "20b", field: "pos_20b" });
  for (let i = 21; i <= 45; i++) fields.push({ label: String(i), field: `pos_${i}` });
  for (let i = 11; i <= 17; i++) fields.push({ label: `e${i}`, field: `e${i}` });
  for (let i = 1; i <= 5; i++) fields.push({ label: `e${i}`, field: `e${i}` });
  for (let i = 27; i >= 21; i--) fields.push({ label: `e${i}`, field: `e${i}` });
  for (let i = 46; i <= 76; i++) fields.push({ label: String(i), field: `pos_${i}` });
  return fields;
})();

export const TrnaEntryService = {
  getModomicsColumns() {
    return [{ label: "Name", field: "name", width: 240 }, ...MODOMICS_FIELD_LABELS.map((x) => ({ ...x, width: 72 }))];
  },

  async fetchTrnaList(species: TrnaSpecies) {
    if (species === "Homo sapiens") {
      const query = `
        query GetHG38($page: PaginationInput) {
          all_hg38(page: $page) {
            __typename
            ... on HG38List {
              total_count
              items { id raw_name AA anticodon type variants species sequence }
            }
            ... on ErrorMessage { message code }
          }
        }
      `;
      const res: any = await gqlRequest({ query, variables: { page: { limit: 5000, offset: 0 } } });
      const data = res?.data?.all_hg38 as Hg38Resp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
      return (data.items || [])
        .map((it: any) => ({
          id: Number(it?.id ?? 0),
          name: String(it?.raw_name ?? it?.name ?? ""),
          sequence: String(it?.sequence ?? ""),
          AA: String(it?.AA ?? ""),
          anticodon: String(it?.anticodon ?? ""),
          type: String(it?.type ?? ""),
          variants: String(it?.variants ?? ""),
          species: String(it?.species ?? species),
        }))
        .sort(compareName);
    }

    if (species === "Mus musculus") {
      const query = `
        query GetMM39($page: PaginationInput) {
          all_mm39(page: $page) {
            __typename
            ... on MM39List {
              total_count
              items { id raw_name AA anticodon type variants species sequence }
            }
            ... on ErrorMessage { message code }
          }
        }
      `;
      const res: any = await gqlRequest({ query, variables: { page: { limit: 5000, offset: 0 } } });
      const data = res?.data?.all_mm39 as Mm39Resp | undefined;
      if (!data) throw new Error("Empty GraphQL response");
      if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
      return (data.items || [])
        .map((it: any) => ({
          id: Number(it?.id ?? 0),
          name: String(it?.raw_name ?? it?.name ?? ""),
          sequence: String(it?.sequence ?? ""),
          AA: String(it?.AA ?? ""),
          anticodon: String(it?.anticodon ?? ""),
          type: String(it?.type ?? ""),
          variants: String(it?.variants ?? ""),
          species: String(it?.species ?? species),
        }))
        .sort(compareName);
    }

    const query = `
      query GetSCE($page: PaginationInput) {
        all_sce(page: $page) {
          __typename
          ... on SCEList {
            total_count
            items { id raw_name name AA anticodon type variants species }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { page: { limit: 5000, offset: 0 } } });
    const data = res?.data?.all_sce as SceResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");
    return (data.items || [])
      .map((it: any) => ({
        id: Number(it?.id ?? 0),
        name: String(it?.raw_name ?? it?.name ?? ""),
        AA: String(it?.AA ?? ""),
        anticodon: String(it?.anticodon ?? ""),
        type: String(it?.type ?? ""),
        variants: String(it?.variants ?? ""),
        species: String(it?.species ?? species),
      }))
      .sort(compareName);
  },

  async fetchModomicsList(species: TrnaSpecies) {
    const fieldList = ["id", "name", "species", "modified_sequence", ...MODOMICS_FIELD_LABELS.map((x) => x.field)].join(" ");
    const query = `
      query GetModomicsBySpecies($sp: String!, $page: PaginationInput) {
        modomics_species(species: $sp, page: $page) {
          __typename
          ... on ModomicsSpeciesList {
            total_count
            has_more
            items { ${fieldList} }
          }
          ... on ErrorMessage { message code }
        }
      }
    `;
    const res: any = await gqlRequest({ query, variables: { sp: species, page: { limit: 2000, offset: 0 } } });
    const data = res?.data?.modomics_species as ModomicsResp | undefined;
    if (!data) throw new Error("Empty GraphQL response");
    if (data.__typename === "ErrorMessage") throw new Error(data.message || "Query error");

    return (data.items || []).map((item: any) => {
      const row: ModomicsRow = {
        id: Number(item?.id ?? 0),
        name: String(item?.name ?? ""),
        species: String(item?.species ?? species),
        modified_sequence: String(item?.modified_sequence ?? ""),
      };

      const keys = ["name", "modified_sequence", ...MODOMICS_FIELD_LABELS.map((x) => x.field)];
      for (const key of keys) {
        const v = item?.[key] ?? "";
        row[key] = v;
        const raw = String(v ?? "");
        row[`${key}_html`] = raw.startsWith("tRNA") ? raw : formatModHtml(raw);
      }
      return row;
    });
  },
};
