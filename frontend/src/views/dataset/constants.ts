import type { CascaderOption } from '@/types/common';


// src/views/dataset/constants.ts
export const DATASET_FILTER_LABELS = {
  first: 'Species / Sample',
  second: 'Technology'
};

export const OPTION_TECHNOLOGY: CascaderOption[] = [
        {
            value: 'Next Generation Sequencing',
            label: 'Next Generation Sequencing',
            children: [
                {
                    value: 'mim-tRNA-seq',
                    label: 'mim-tRNA-seq',
                }, 
                {
                    value: 'QuantM-tRNA-seq',
                    label: 'QuantM-tRNA-seq',
                }, 
                {
                    value: 'hydro-tRNA-seq',
                    label: 'hydro-tRNA-seq',
                },
                {
                    value: 'DM-tRNA-seq',
                    label: 'DM-tRNA-seq',
                },
                {
                    value: 'ARM-tRNA-seq',
                    label: 'ARM-tRNA-seq',
                },
                {
                    value: 'YAMAT-seq',
                    label: 'YAMAT-seq',
                },
                {
                    value: 'AQRNA-seq',
                    label: 'AQRNA-seq',
                },
            ]
        },
        {
            value: 'Sequencing for Specific Modifications',
            label: 'Sequencing for Specific Modifications',
            children: [
                {
                    value: 'Pseudo-seq',
                    label: 'Pseudo-seq',
                },
                //   {
                //   value: 'BS-seq',
                //   label: 'BS-seq',
                // },
                {
                value: 'm1A-seq',
                label: 'm1A-seq',
                },

            ]
        },
        {
            value: 'Third Generation Sequencing',
            label: 'Third Generation Sequencing',
            children: [
                {
                    value: 'nanopore',
                    label: 'nanopore',
                }
            ]
        },
    ]
export const OPTION_SAMPLE: CascaderOption[] = [
        {
            value: 'Homo sapiens',
            label: 'Homo sapiens',
            children: [
                {value: 'kucg hiPSC', label: 'kucg hiPSC'},
                {value: 'K562', label: 'K562'},
                {value: 'HEK293T', label: 'HEK293T'},
                {value: 'GM05372', label: 'GM05372'},
                {value: 'BT-20', label: 'BT-20'},
                {value: 'SK-BR-3', label: 'SK-BR-3'},
                {value: 'MCF-7', label: 'MCF-7'},
                {value: 'NHEK', label: 'NHEK'},
                {value: 'FaDu cell line', label: 'FaDu cell line'},
            ]
        },
        {
            value: 'Mus musculus',
            label: 'Mus musculus',
            children: [
                {value: 'heart', label: 'heart'},
                {value: 'liver', label: 'liver'},
                {value: 'cerebellum', label: 'cerebellum'},
                {value: 'cortex', label: 'cortex'},
                {value: 'medulla oblongata',label: 'medulla oblongata'},
                {value: 'spinal cord', label: 'spinal cord'},
                {value: 'tibialis', label: 'tibialis'},
                {value: 'brain',label: 'brain'},
                {value: 'intestine', label: 'intestine'},
                {value: 'kidney', label: 'kidney'},
                {value: 'CD4 T-cells, B6', label: 'CD4 T-cells, B6'},
                {value: 'fibroblasts, MC57G', label: 'fibroblasts, MC57G'}
            ]
        },
        {
            value: 'Saccharomyces cerevisiae',
            label: 'Saccharomyces cerevisiae',
            children: [
                {value: 'BY4741', label: 'BY4741'},
                {value: 'YWG11', label: 'YWG11'},
            ]
        },
        {
            value: 'Escherichia coli',
            label: 'Escherichia coli',
            children: [
                {value: 'MRE600', label: 'MRE600'},
            ]
        },
        // {
        //   value: 'Schizosaccharomyces pombe',
        //   label: 'Schizosaccharomyces pombe',
        //   children: [
        //     {value: 'ED668 h+, ade6-M216 ura4-D18 leu1-32', label: 'ED668 h+, ade6-M216 ura4-D18 leu1-32'},
        //   ]
        // },
        {
            value: 'Drosophila melanogaster',
            label: 'Drosophila melanogaster',
            children: [
                {value: 'BG3-c2', label: 'BG3-c2'},
            ]
        },
        // {
        //   value: 'Solanum tuberosum',
        //   label: 'Solanum tuberosum',
        //   children: [
        //     {value: 'Leaf', label: 'Leaf'},
        //   ]
        // },
        // {
        //   value: 'Oryza sativa',
        //   label: 'Oryza sativa',
        //   children: [
        //     {value: 'Leaf', label: 'Leaf'},
        //   ]
        // },
        // {
        //   value: 'Medicago truncatula',
        //   label: 'Medicago truncatula',
        //   children: [
        //     {value: 'Leaf', label: 'Leaf'},
        //   ]
        // },
        {
            value: 'Arabidopsis thaliana',
            label: 'Arabidopsis thaliana',
            children: [
                {value: 'Leaf', label: 'Leaf'},
            ]
        },
        {
            value: 'Mycobacterium tuberculosis variant bovis BCG',
            label: 'Mycobacterium tuberculosis variant bovis BCG',
            children: [
                {value: 'Pasteur 1173P2', label: 'Pasteur 1173P2'},
            ]
        },

    ]