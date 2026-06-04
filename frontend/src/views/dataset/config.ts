import type { TableColumn } from '@/config/schemas/table';
import type { TableMasterConfig } from '@/types/datatablemaster';
import { OPTION_SAMPLE, OPTION_TECHNOLOGY } from './constants';

export const DATASET_COLUMNS: TableColumn[] = [
  { field: 'Dataset', title: 'Dataset', renderType: 'important', width: 240},
  { field: 'Species', title: 'Species', renderType: 'important', width: 200},
  { field: 'Sample', title: 'Sample', renderType: 'list', minWidth: 160 },
  { field: 'Technology', title: 'Technology', renderType: 'important' , minWidth: 180},
  { field: 'Treatment', title: 'Treatment', renderType: 'tag', minWidth: 150  },
  { field: 'TechnologyClass', title: 'Tech Class',width: 210},
  { field: 'GSE', title: 'GSE', minWidth: 120 },
  { field: 'GSM', title: 'GSM', minWidth: 120},
  { field: 'SRR', title: 'SRR', renderType: 'list', minWidth: 120 }
];



export const DATASET_PAGE_CONFIG: TableMasterConfig = {
  // 🚀 低代码核心：控制排版顺序
  layout: ['header', 'filter', 'actions', 'table'],
  
  labels: {
    title: 'Dataset',
    icon: 'Database', // 指定图标
    description: 'Explore and download tModBase sequencing data', // 指定描述
    filterFirst: 'Species/Sample:',
    filterSecond: 'Technology:'
  },
  filterOptions: {
    first: OPTION_SAMPLE,    // 對應 Species/Sample 的級聯數據
    second: OPTION_TECHNOLOGY // 對應 Technology 的級聯數據
  },
  features: {
    exportEnabled: true,
    exportFilename: 'tmodbase_datasets'
  },
  columns: DATASET_COLUMNS,
};