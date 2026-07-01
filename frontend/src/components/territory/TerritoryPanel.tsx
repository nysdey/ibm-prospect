import { useState, useMemo } from 'react'
import type { Account, TerritoryStats } from '../../types'
import styles from './TerritoryPanel.module.css'

interface Props {
  onLaunch?: (message: string) => void
}

const BUCKET_LABELS: Record<string, string> = {
  high: 'High Priority',
  warm: 'Warm Nurture',
  long: 'Long-Range',
  hold: 'No Fit / Hold',
}
const BUCKET_CADENCE: Record<string, string> = {
  high: 'C&D FlashSystem / Fusion VMWare',
  warm: 'Client Intro / Flash Availability',
  long: 'PowerVS Prospecting Day blitz',
  hold: 'Monitor for trigger events',
}

// Hardcoded seed accounts — TX South · TX North · LA · C&D · FY2026
// Scores computed from scoring_service logic (static signals only, no enrichment)
const SEED_ACCOUNTS: Account[] = [
  { id: '0000452', account_name: 'IA American Warranty', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-3 New Client' },
  { id: '0001592', account_name: 'Alamo Fireworks Inc', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-3 New Client' },
  { id: '0001882', account_name: 'Otto Candies Inc', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-3 New Client' },
  { id: '0001902', account_name: 'Otto Candies LLC', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-3 New Client' },
  { id: '0003282', account_name: 'Champions Industries Inc', industry: 'Energy & Utilities', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-2 New Client' },
  { id: '0004059', account_name: 'Activepure Technologies, LLC', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-2 New Client' },
  { id: '0004217', account_name: 'A & A Cable Contractors Inc', industry: 'Media & Entertainment', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0006395', account_name: 'Praeses, L.L.C.', industry: 'Telecommunications', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-3 New Client' },
  { id: '0008038', account_name: 'Associated Terminals of St Bernard LLC', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0010103', account_name: 'Farmers Electric', industry: 'Energy & Utilities', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0010588', account_name: 'SecureTech', industry: 'Telecommunications', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-2 New Client' },
  { id: '0010626', account_name: 'Alliance for Multicultural Community Services', industry: 'Media & Entertainment', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0011600', account_name: 'DIAB Inc', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0011863', account_name: 'Murray A Goldenberg Textiles Inc', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0012130', account_name: 'Farmers Electric', industry: 'Energy & Utilities', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0012588', account_name: 'Hidalgo Irrigation', industry: 'Consumer Products', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0012973', account_name: 'Allegiance Crane & Equipment LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0013785', account_name: 'Allied International Emergency', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0014147', account_name: 'Aspen Site Rentals, LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0016131', account_name: 'AENTROPY, LLC', industry: 'Media & Entertainment', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-2 New Client' },
  { id: '0016336', account_name: 'ACM Transportation LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0016554', account_name: 'American Gold Exchange', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0019651', account_name: 'Sunny Sky Products, LLC', industry: 'Consumer Products', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0022837', account_name: 'Arrington Lumber', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0027632', account_name: 'AB IS Computer', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0031777', account_name: 'Ambipar Response Florida LLC', industry: 'Energy & Utilities', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY-1 New Client' },
  { id: '0031888', account_name: 'Abatix Corp.', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0032180', account_name: 'Aberrated Systems', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0033872', account_name: 'Ayala Electric Enterprise', industry: 'Energy & Utilities', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034287', account_name: 'Allegiant Life Safety Systems LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034296', account_name: 'AAA SNS', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034302', account_name: 'Autism Way Trucking LLC', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034332', account_name: 'ITI Manufacturing Inc', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0034582', account_name: 'Appliance Repair Connection LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034650', account_name: 'Automation Nation', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0034708', account_name: 'Avalon Marble, LLC', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0035024', account_name: 'Angels in the Field LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0035236', account_name: 'Apna Time Inc.', industry: 'Media & Entertainment', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0035589', account_name: 'Citation Logistics LLC', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0035605', account_name: 'Apex Trader Funding Inc', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0035611', account_name: 'Aligned by Design Marketing, LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0035669', account_name: 'ATX Gaming Entertainment LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0035674', account_name: 'Ash Nash LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0035797', account_name: 'Absolute Data Access', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0036027', account_name: 'American Transport Line LLC', industry: 'Travel & Transportation', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 15, score_breakdown: { ibm_existing_spend: 8, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036032', account_name: 'Austin Panthers LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036332', account_name: 'A and T Classic Enterprises', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036403', account_name: 'Ayalasemperstrong Ventures Inc.', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036546', account_name: 'AV Solutions, L.L.C.', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036576', account_name: 'Amanzi Party Rentals', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036679', account_name: 'Axiom Advisors LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036830', account_name: 'Astromegistus LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0036907', account_name: 'AMAJS, LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037003', account_name: 'AD Global Trading Group LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037026', account_name: 'A.J.S. Above Average LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037062', account_name: 'Ashwa 1, Inc.', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037072', account_name: 'ATD Painting', industry: 'Retail', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037083', account_name: 'Accelerated Auto Rentals LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037219', account_name: 'Anitech LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037340', account_name: 'Andromeda Imports LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037411', account_name: 'Altysys Inc', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 11, score_breakdown: { vmware_broadcom_signal: 4, white_space: 7 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX North C&D', status: 'New', sub_status: 'Whitespace' },
  { id: '0037465', account_name: 'Andrew Dunn DBA Eschaton Ventures', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037601', account_name: 'Audio Video Production Group, LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE LA C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037618', account_name: 'A All Animal Control of North TX', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037780', account_name: 'Arneco', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
  { id: '0037818', account_name: 'Alpha Surveillance Systems LLC', industry: 'Wholesale Distribution & Services', sub_industry: null, global_annual_revenue: 0, ibm_spend_23_26: 0, score: 30, score_breakdown: { ibm_existing_spend: 8, sap_ecc_signal: 15, vmware_broadcom_signal: 4, engagement_recency: 3 }, cadence_bucket: 'hold', cadence_name: null, enrichment_status: 'pending', coverage_name: 'US - ACT CORE TX South C&D', status: 'Existing', sub_status: 'PY New Client' },
]

function computeStats(accounts: Account[]): TerritoryStats {
  return {
    total: accounts.length,
    high: accounts.filter((a) => a.cadence_bucket === 'high').length,
    warm: accounts.filter((a) => a.cadence_bucket === 'warm').length,
    long: accounts.filter((a) => a.cadence_bucket === 'long').length,
    hold: accounts.filter((a) => a.cadence_bucket === 'hold').length,
  }
}

export default function TerritoryPanel({ onLaunch }: Props) {
  const [search, setSearch] = useState('')
  const [bucketFilter, setBucketFilter] = useState('')

  const filtered = useMemo(() => {
    let list = SEED_ACCOUNTS
    if (bucketFilter) list = list.filter((a) => a.cadence_bucket === bucketFilter)
    if (search) {
      const q = search.toLowerCase()
      list = list.filter((a) => a.account_name.toLowerCase().includes(q))
    }
    return [...list].sort((a, b) => b.score - a.score)
  }, [search, bucketFilter])

  const stats = useMemo(() => computeStats(SEED_ACCOUNTS), [])

  return (
    <div className={styles.panel}>
      <h2 className={styles.heading}>Territory Dashboard</h2>
      <p className={styles.sub}>TX South · TX North · LA · Commercial &amp; Distribution · FY2026</p>

      <div className={styles.statRow}>
        {(['high', 'warm', 'long', 'hold'] as const).map((b) => (
          <button
            key={b}
            className={`${styles.statCard} ${styles[b]} ${bucketFilter === b ? styles.statActive : ''}`}
            onClick={() => setBucketFilter(bucketFilter === b ? '' : b)}
          >
            <div className={styles.statNum}>{stats[b]}</div>
            <div className={styles.statLabel}>{BUCKET_LABELS[b]}</div>
            <div className={styles.statCadence}>→ {BUCKET_CADENCE[b]}</div>
          </button>
        ))}
      </div>

      <div className={styles.toolbar}>
        <input
          className={styles.searchBox}
          placeholder="Search accounts..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className={styles.btnGhost} onClick={() => { setSearch(''); setBucketFilter('') }}>Clear filters</button>
        <button className={styles.btnPrimary}>Sync Salesforce</button>
      </div>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th>Account</th>
              <th>Industry</th>
              <th>Status</th>
              <th>Sub-Status</th>
              <th>Coverage</th>
              <th>Score</th>
              <th>Bucket</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr><td colSpan={8} className={styles.loadingCell}>No accounts match your filters.</td></tr>
            ) : (
              filtered.map((acc) => (
                <tr key={acc.id}>
                  <td className={styles.acctName}>{acc.account_name}</td>
                  <td className={styles.muted}>{acc.industry ?? '—'}</td>
                  <td className={styles.muted}>{acc.status ?? '—'}</td>
                  <td className={styles.muted}>{acc.sub_status ?? '—'}</td>
                  <td className={styles.muted} style={{ fontSize: '11px' }}>{acc.coverage_name ?? '—'}</td>
                  <td>
                    <div className={styles.scoreCol}>
                      <div className={styles.scoreTrack}>
                        <div className={`${styles.scoreFill} ${styles[acc.cadence_bucket]}`} style={{ width: `${acc.score}%` }} />
                      </div>
                      <span className={`${styles.scoreNum} ${styles[acc.cadence_bucket]}`}>{acc.score}</span>
                    </div>
                  </td>
                  <td>
                    <span className={`${styles.pill} ${styles[acc.cadence_bucket]}`}>
                      <span className={styles.pillDot} />
                      {BUCKET_LABELS[acc.cadence_bucket]}
                    </span>
                  </td>
                  <td>
                    <button
                      className={styles.briefLink}
                      onClick={() => onLaunch?.(`Give me a 2-minute executive brief before I walk into ${acc.account_name}.`)}
                    >
                      Brief →
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
