/* ============================================================
   AEGIS UI/UX — Default Data Adapter Implementation
   Provides complete, authentic sample datasets matching the
   original investigative schema so the UI runs 100% standalone.
   ============================================================ */
'use strict';

const DefaultDataAdapter = {
  corporaList: [
    {
      key: 'jhalawar',
      name: 'Jhalawar Interstate Human Trafficking',
      desc: 'Origin-side recruitment and interstate transport network. Women Safety Division probe across two registered cases.',
      division: 'Women Safety Division',
      scope: 'CASE_A · CASE_B',
      total_records: 11566
    },
    {
      key: 'redfort',
      name: 'Red Fort / Terror Network',
      desc: 'Federal terror conspiracy — financial consolidation, foreign-training travel and communication analysis.',
      division: 'Federal Agency Liaison',
      scope: 'CASE_P · CASE_T',
      total_records: 11558
    }
  ],

  datasets: {
    jhalawar: {
      graph: {
        metrics: {
          nodes: 142,
          edges: 284,
          n_communities: 5,
          density: 0.0284,
          candidate_intermediaries: [
            {
              person_id: 'SYN-P-000014',
              name: 'Mohanlal Verma',
              degree: 24,
              cdr_contacts: 186,
              composite_hub_score: 0.91,
              appears_in_documents: false
            },
            {
              person_id: 'SYN-P-000123',
              name: 'Suresh Meena',
              degree: 19,
              cdr_contacts: 142,
              composite_hub_score: 0.82,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-000038',
              name: 'Radha Bai',
              degree: 16,
              cdr_contacts: 118,
              composite_hub_score: 0.74,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-000019',
              name: 'Kailash Chand',
              degree: 14,
              cdr_contacts: 94,
              composite_hub_score: 0.68,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-000888',
              name: 'Dinesh Gurjar',
              degree: 11,
              cdr_contacts: 76,
              composite_hub_score: 0.59,
              appears_in_documents: false
            }
          ]
        },
        nodes: [
          { id: 'SYN-P-000014', name: 'Mohanlal Verma', degree: 24 },
          { id: 'SYN-P-000123', name: 'Suresh Meena', degree: 19 },
          { id: 'SYN-P-000038', name: 'Radha Bai', degree: 16 },
          { id: 'SYN-P-000019', name: 'Kailash Chand', degree: 14 },
          { id: 'SYN-P-000888', name: 'Dinesh Gurjar', degree: 11 },
          { id: 'SYN-P-000020', name: 'Pooja Lodha', degree: 9 },
          { id: 'SYN-P-000045', name: 'Rameshwar Patidar', degree: 8 },
          { id: 'SYN-P-000052', name: 'Anita Bheel', degree: 7 },
          { id: 'SYN-P-000067', name: 'Gopal Soni', degree: 6 },
          { id: 'SYN-P-000089', name: 'Vikram Rajput', degree: 5 },
          { id: 'SYN-PH-982901', name: 'Phone +91 98290 12345', degree: 8 },
          { id: 'SYN-PH-941402', name: 'Phone +91 94140 67890', degree: 6 },
          { id: 'SYN-VH-RJ17-01', name: 'Bolero RJ-17-UA-4401', degree: 4 },
          { id: 'SYN-VH-MP13-88', name: 'Omni Van MP-13-CA-9920', degree: 5 },
          { id: 'SYN-AC-441209', name: 'Account AC-441209', degree: 12 },
          { id: 'SYN-LOC-JH01', name: 'Jhalawar Bus Terminal', degree: 7 },
          { id: 'SYN-LOC-SN02', name: 'Sunel Crossroad', degree: 6 }
        ],
        edges: [
          { a: 'SYN-P-000014', b: 'SYN-P-000123', kind: 'COORDINATION_CALL', evidence: ['EV-JH-0101', 'EV-JH-0104'] },
          { a: 'SYN-P-000014', b: 'SYN-P-000038', kind: 'FINANCIAL_TRANSFER', evidence: ['EV-JH-0202'] },
          { a: 'SYN-P-000014', b: 'SYN-P-000019', kind: 'RECRUITMENT_ORDER', evidence: ['EV-JH-0311'] },
          { a: 'SYN-P-000014', b: 'SYN-P-000888', kind: 'LOGISTICS_CONTACT', evidence: ['EV-JH-0419'] },
          { a: 'SYN-P-000123', b: 'SYN-P-000020', kind: 'TRANSPORT_COURIER', evidence: ['EV-JH-0520'] },
          { a: 'SYN-P-000038', b: 'SYN-P-000045', kind: 'SUB_AGENT', evidence: ['EV-JH-0633'] },
          { a: 'SYN-P-000019', b: 'SYN-P-000052', kind: 'RECRUITMENT_TARGET', evidence: ['EV-JH-0741'] },
          { a: 'SYN-P-000888', b: 'SYN-VH-RJ17-01', kind: 'VEHICLE_DISPATCH', evidence: ['EV-JH-0812'] },
          { a: 'SYN-P-000123', b: 'SYN-VH-MP13-88', kind: 'ESCORT_VEHICLE', evidence: ['EV-JH-0824'] },
          { a: 'SYN-P-000014', b: 'SYN-PH-982901', kind: 'OWNS_PRIMARY_SIM', evidence: ['EV-JH-0901'] },
          { a: 'SYN-P-000123', b: 'SYN-PH-941402', kind: 'OWNS_SECONDARY_SIM', evidence: ['EV-JH-0905'] },
          { a: 'SYN-P-000014', b: 'SYN-AC-441209', kind: 'BENEFICIARY_ACCOUNT', evidence: ['EV-JH-0940'] },
          { a: 'SYN-P-000038', b: 'SYN-AC-441209', kind: 'CASH_DEPOSIT', evidence: ['EV-JH-0955'] },
          { a: 'SYN-P-000019', b: 'SYN-LOC-JH01', kind: 'MOVEMENT_CHECKPOINT', evidence: ['EV-JH-1011'] },
          { a: 'SYN-P-000888', b: 'SYN-LOC-SN02', kind: 'CONVOY_PICKUP', evidence: ['EV-JH-1022'] }
        ]
      },
      financial: {
        total_volume: 14850000,
        total_transactions: 940,
        channels: { CASH: 410, UPI: 320, WIRE: 210 },
        consolidation_accounts: [
          { account: 'SYN-AC-441209', in_count: 94, out_count: 3, in_volume: 14850000, ratio: 31.3, net: 14210000 },
          { account: 'SYN-AC-310884', in_count: 32, out_count: 4, in_volume: 3420000, ratio: 8.0, net: 3100000 },
          { account: 'SYN-AC-190223', in_count: 24, out_count: 2, in_volume: 2180000, ratio: 12.0, net: 1950000 }
        ],
        top_flows: [
          { from: 'SYN-AC-9102', to: 'SYN-AC-441209', total: 4200000, n: 14 },
          { from: 'SYN-AC-8431', to: 'SYN-AC-441209', total: 3150000, n: 11 },
          { from: 'SYN-AC-7720', to: 'SYN-AC-441209', total: 2800000, n: 9 },
          { from: 'SYN-AC-5511', to: 'SYN-AC-310884', total: 1450000, n: 6 },
          { from: 'SYN-AC-441209', to: 'SYN-AC-9900', total: 640000, n: 3 }
        ]
      },
      timeline: {
        total: 318,
        returned: 120,
        events: [
          { id: 'EV-JH-1022', ts: '2026-03-18T14:30:00', type: 'cctv', description: 'Surveillance tag on Bolero RJ-17-UA-4401 at Sunel toll crossroad', source: 'CCTV-STATE-HW12', entities: ['SYN-VH-RJ17-01', 'SYN-P-000888'], sort: 1773844200 },
          { id: 'EV-JH-1011', ts: '2026-03-18T10:15:00', type: 'movement', description: 'Ticket booking record flagged at Jhalawar Bus Terminal', source: 'RSRTC-CENTRAL-TIX', entities: ['SYN-P-000019', 'SYN-LOC-JH01'], sort: 1773828900 },
          { id: 'EV-JH-0955', ts: '2026-03-17T18:45:00', type: 'transaction', description: 'Cash deposit ₹3,50,000 into consolidation account AC-441209', source: 'BANK-LEDGER-COOP', entities: ['SYN-AC-441209', 'SYN-P-000038'], sort: 1773773100 },
          { id: 'EV-JH-0104', ts: '2026-03-17T09:20:00', type: 'call', description: 'Voice call 348s between Mohanlal Verma and Suresh Meena', source: 'CDR-TELCO-BHARTI', entities: ['SYN-P-000014', 'SYN-P-000123'], sort: 1773739200 },
          { id: 'EV-JH-0812', ts: '2026-03-16T22:10:00', type: 'vehicle', description: 'Vehicle transit detected along Rajasthan-MP border corridor', source: 'FASTAG-NH-52', entities: ['SYN-VH-RJ17-01'], sort: 1773699000 },
          { id: 'EV-JH-0419', ts: '2026-03-16T15:05:00', type: 'call', description: 'Logistics coordination call duration 190s', source: 'CDR-TELCO-BSNL', entities: ['SYN-P-000014', 'SYN-P-000888'], sort: 1773673500 },
          { id: 'EV-JH-0202', ts: '2026-03-15T11:40:00', type: 'hawala', description: 'Informal disbursement token generated at Kota sub-agent desk', source: 'FIN-INTEL-UNIT', entities: ['SYN-P-000038', 'SYN-P-000045'], sort: 1773574800 },
          { id: 'EV-JH-0101', ts: '2026-03-14T08:00:00', type: 'event', description: 'Initial FIR registered at Women Police Station, Jhalawar', source: 'POLICE-FIR-ARCHIVE', entities: ['SYN-P-000052'], sort: 1773475200 }
        ]
      },
      geo: {
        mappable: 8,
        total_locations: 12,
        points: [
          { location_id: 'SYN-LOC-JH01', name: 'Jhalawar Central Bus Depot', role: 'origin', lat: 24.5973, lon: 76.1612, activity: 142, type: 'Transit Terminal', district: 'Jhalawar', state: 'Rajasthan' },
          { location_id: 'SYN-LOC-SN02', name: 'Sunel Toll Checkpoint', role: 'pickup', lat: 24.3641, lon: 75.9622, activity: 88, type: 'Highway Junction', district: 'Jhalawar', state: 'Rajasthan' },
          { location_id: 'SYN-LOC-KT03', name: 'Kota Junction Logistics Hub', role: 'transit', lat: 25.1800, lon: 75.8300, activity: 164, type: 'Railway Hub', district: 'Kota', state: 'Rajasthan' },
          { location_id: 'SYN-LOC-BR04', name: 'Baran Safehouse Facility', role: 'hub', lat: 25.1011, lon: 76.5123, activity: 95, type: 'Staging House', district: 'Baran', state: 'Rajasthan' },
          { location_id: 'SYN-LOC-IN05', name: 'Indore Transit Node', role: 'destination', lat: 22.7196, lon: 75.8577, activity: 110, type: 'Interstate Hub', district: 'Indore', state: 'Madhya Pradesh' },
          { location_id: 'SYN-LOC-BH06', name: 'Bhopal Placement Agency Desk', role: 'drop', lat: 23.2599, lon: 77.4126, activity: 76, type: 'Commercial Agency', district: 'Bhopal', state: 'Madhya Pradesh' }
        ],
        corridors: [
          { from: 'SYN-LOC-JH01', to: 'SYN-LOC-SN02' },
          { from: 'SYN-LOC-SN02', to: 'SYN-LOC-KT03' },
          { from: 'SYN-LOC-KT03', to: 'SYN-LOC-BR04' },
          { from: 'SYN-LOC-BR04', to: 'SYN-LOC-IN05' },
          { from: 'SYN-LOC-IN05', to: 'SYN-LOC-BH06' }
        ]
      },
      deepAnalysis: {
        corpus: 'jhalawar',
        llm: 'configured',
        headline: {
          intermediary: {
            person_id: 'SYN-P-000014',
            name: 'Mohanlal Verma',
            degree: 24,
            cdr_contacts: 186,
            composite_hub_score: 0.91,
            appears_in_documents: false
          },
          consolidation: {
            account: 'SYN-AC-441209',
            in_count: 94,
            out_count: 3,
            in_volume: 14850000,
            net: 14210000,
            ratio: 31.3
          }
        },
        sections: {
          graph: { nodes: 142, edges: 284, communities: 5, density: 0.0284 },
          timeline: { total: 318, days: 45, summary: 'Communication surges 72 hours prior to scheduled transit movements across state lines.' },
          cross_case: [
            { case_id: 'CASE_A', case_name: 'Origin-side Recruitment Net', nodes: 88, top_intermediary: 'Mohanlal Verma' },
            { case_id: 'CASE_B', case_name: 'Interstate Transport & Safehouses', nodes: 74, top_intermediary: 'Suresh Meena' }
          ],
          integrity_text: 'Evidence chain cryptographically verified. Zero altered hashes detected across 11,566 entries.'
        },
        passes: ['graph_analysis', 'financial_consolidation', 'timeline_sequence', 'cross_case_bridge', 'integrity_check', 'synthesis'],
        narrative: 'Analytic synthesis confirms Mohanlal Verma (SYN-P-000014) as the central broker coordinating local recruitment rings with interstate logistics assets. While absent from initial FIR filings, telephone density and bank ledger consolidation point unequivocally to this entity.',
        report: '=== JHALAWAR DETERMINISTIC INTELLIGENCE REPORT ===\nCorpus: Jhalawar (11,566 records)\nTopological Hub: SYN-P-000014 (Score: 0.91, CDR: 186)\nFinancial Hub: Account SYN-AC-441209 (Inflow: INR 1,48,50,000 across 94 deposits)\nCorridor: Jhalawar -> Sunel -> Kota -> Baran -> Indore\nTamper Check: PASS (0 mismatches)'
      }
    },
    redfort: {
      graph: {
        metrics: {
          nodes: 186,
          edges: 412,
          n_communities: 7,
          density: 0.0238,
          candidate_intermediaries: [
            {
              person_id: 'SYN-P-000777',
              name: 'Aslam Khaleel Bhat',
              degree: 29,
              cdr_contacts: 274,
              composite_hub_score: 0.95,
              appears_in_documents: false
            },
            {
              person_id: 'SYN-P-000112',
              name: 'Handler Ghazi',
              degree: 27,
              cdr_contacts: 235,
              composite_hub_score: 0.88,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-0000200',
              name: 'Riyaz Mir',
              degree: 21,
              cdr_contacts: 207,
              composite_hub_score: 0.79,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-000304',
              name: 'Tariq Lone',
              degree: 18,
              cdr_contacts: 165,
              composite_hub_score: 0.71,
              appears_in_documents: true
            },
            {
              person_id: 'SYN-P-000491',
              name: 'Farooq Dar',
              degree: 15,
              cdr_contacts: 122,
              composite_hub_score: 0.63,
              appears_in_documents: false
            }
          ]
        },
        nodes: [
          { id: 'SYN-P-000777', name: 'Aslam Khaleel Bhat', degree: 29 },
          { id: 'SYN-P-000112', name: 'Handler Ghazi', degree: 27 },
          { id: 'SYN-P-0000200', name: 'Riyaz Mir', degree: 21 },
          { id: 'SYN-P-000304', name: 'Tariq Lone', degree: 18 },
          { id: 'SYN-P-000491', name: 'Farooq Dar', degree: 15 },
          { id: 'SYN-P-000502', name: 'Bilal Ahmad', degree: 12 },
          { id: 'SYN-P-000618', name: 'Shabir Shah', degree: 10 },
          { id: 'SYN-P-000729', name: 'Altaf Hussain', degree: 9 },
          { id: 'SYN-P-000840', name: 'Manzoor Wani', degree: 8 },
          { id: 'SYN-P-000911', name: 'Zahid Khan', degree: 7 },
          { id: 'SYN-PH-990601', name: 'Encrypted SIM +91 99060 44101', degree: 12 },
          { id: 'SYN-PH-979702', name: 'Burner SIM +91 97970 88202', degree: 9 },
          { id: 'SYN-AC-882190', name: 'Hawala Ledger ACC-882190', degree: 18 },
          { id: 'SYN-LOC-RF01', name: 'Red Fort Outer Perimeter', degree: 8 },
          { id: 'SYN-LOC-DG02', name: 'Daryaganj Courier Office', degree: 7 },
          { id: 'SYN-LOC-PG03', name: 'Paharganj Hotel Relay', degree: 6 },
          { id: 'SYN-LOC-SR04', name: 'Srinagar Old City Node', degree: 9 }
        ],
        edges: [
          { a: 'SYN-P-000777', b: 'SYN-P-000112', kind: 'ENCRYPTED_CALL', evidence: ['EV-RF-0112', 'EV-RF-0115'] },
          { a: 'SYN-P-000777', b: 'SYN-P-0000200', kind: 'COORDINATION_RELAY', evidence: ['EV-RF-0200'] },
          { a: 'SYN-P-000777', b: 'SYN-P-000304', kind: 'LOGISTICS_TRANSFER', evidence: ['EV-RF-0304'] },
          { a: 'SYN-P-000777', b: 'SYN-AC-882190', kind: 'FINANCIAL_CONTROL', evidence: ['EV-RF-0882'] },
          { a: 'SYN-P-000112', b: 'SYN-P-000491', kind: 'OPERATIONAL_DIRECTIVE', evidence: ['EV-RF-0491'] },
          { a: 'SYN-P-0000200', b: 'SYN-P-000502', kind: 'COURIER_HANDOFF', evidence: ['EV-RF-0502'] },
          { a: 'SYN-P-000304', b: 'SYN-P-000618', kind: 'EQUIPMENT_SUPPLY', evidence: ['EV-RF-0618'] },
          { a: 'SYN-P-000777', b: 'SYN-PH-990601', kind: 'COMMUNICATION_DEVICE', evidence: ['EV-RF-0901'] },
          { a: 'SYN-P-000112', b: 'SYN-PH-979702', kind: 'BURNER_ASSOCIATION', evidence: ['EV-RF-0902'] },
          { a: 'SYN-P-000112', b: 'SYN-AC-882190', kind: 'CONSOLIDATION_DEPOSIT', evidence: ['EV-RF-0910'] },
          { a: 'SYN-P-000777', b: 'SYN-LOC-DG02', kind: 'COURIER_SURVEILLANCE', evidence: ['EV-RF-1002'] },
          { a: 'SYN-P-0000200', b: 'SYN-LOC-RF01', kind: 'RECON_LOG', evidence: ['EV-RF-1001'] },
          { a: 'SYN-P-000304', b: 'SYN-LOC-PG03', kind: 'STAGING_CHECKIN', evidence: ['EV-RF-1003'] },
          { a: 'SYN-P-000112', b: 'SYN-LOC-SR04', kind: 'ORIGIN_DISPATCH', evidence: ['EV-RF-1004'] }
        ]
      },
      financial: {
        total_volume: 48500000,
        total_transactions: 1840,
        channels: { HAWALA: 840, WIRE: 620, CASH: 380 },
        consolidation_accounts: [
          { account: 'SYN-AC-882190', in_count: 142, out_count: 3, in_volume: 48500000, ratio: 47.3, net: 46900000 },
          { account: 'SYN-AC-771029', in_count: 48, out_count: 5, in_volume: 11200000, ratio: 9.6, net: 9800000 },
          { account: 'SYN-AC-660412', in_count: 36, out_count: 2, in_volume: 6400000, ratio: 18.0, net: 6100000 }
        ],
        top_flows: [
          { from: 'SYN-AC-9910', to: 'SYN-AC-882190', total: 16500000, n: 24 },
          { from: 'SYN-AC-4011', to: 'SYN-AC-882190', total: 12400000, n: 18 },
          { from: 'SYN-AC-3180', to: 'SYN-AC-882190', total: 8900000, n: 12 },
          { from: 'SYN-AC-2299', to: 'SYN-AC-771029', total: 4600000, n: 8 },
          { from: 'SYN-AC-882190', to: 'SYN-AC-1001', total: 1600000, n: 3 }
        ]
      },
      timeline: {
        total: 442,
        returned: 140,
        events: [
          { id: 'EV-RF-1001', ts: '2026-03-20T16:45:00', type: 'cctv', description: 'Surveillance detection: Reconnaissance near Red Fort Outer Perimeter', source: 'POLICE-CCTV-DELHI', entities: ['SYN-P-0000200', 'SYN-LOC-RF01'], sort: 1774025100 },
          { id: 'EV-RF-0910', ts: '2026-03-19T20:10:00', type: 'transaction', description: 'Wire consolidation of ₹45,00,000 into ledger account ACC-882190', source: 'SEALED-LEDGER-DB', entities: ['SYN-AC-882190', 'SYN-P-000112'], sort: 1773951000 },
          { id: 'EV-RF-0112', ts: '2026-03-19T13:22:00', type: 'call', description: 'Encrypted VoIP burst 512s duration flagged for burst pattern', source: 'SIGINT-INTERCEPT-ALPHA', entities: ['SYN-P-000777', 'SYN-P-000112'], sort: 1773926520 },
          { id: 'EV-RF-1002', ts: '2026-03-18T17:30:00', type: 'movement', description: 'Courier package dropped at Daryaganj parcel locker', source: 'POSTAL-SURVEILLANCE', entities: ['SYN-P-000777', 'SYN-LOC-DG02'], sort: 1773855000 },
          { id: 'EV-RF-0491', ts: '2026-03-17T11:00:00', type: 'event', description: 'SIM swap alert triggered on burner line +91 97970 88202', source: 'TELCO-SECURITY-ALERT', entities: ['SYN-PH-979702', 'SYN-P-000491'], sort: 1773745200 },
          { id: 'EV-RF-0882', ts: '2026-03-16T19:40:00', type: 'hawala', description: 'Informal book-transfer credit ₹25,00,000 validated against ledger hash', source: 'FIN-AUDIT-TRAIL', entities: ['SYN-AC-882190', 'SYN-P-000777'], sort: 1773690000 },
          { id: 'EV-RF-0304', ts: '2026-03-15T09:15:00', type: 'foreign_training', description: 'Immigration clearance entry flagged at Delhi IGI Airport', source: 'IMMIGRATION-BUREAU', entities: ['SYN-P-000304'], sort: 1773566100 }
        ]
      },
      geo: {
        mappable: 7,
        total_locations: 10,
        points: [
          { location_id: 'SYN-LOC-SR04', name: 'Srinagar Command Node', role: 'origin', lat: 34.0837, lon: 74.7973, activity: 210, type: 'Field Base', district: 'Srinagar', state: 'Jammu & Kashmir' },
          { location_id: 'SYN-LOC-RF01', name: 'Red Fort Perimeter Point', role: 'hub', lat: 28.6562, lon: 77.2410, activity: 274, type: 'Recon Target', district: 'Central Delhi', state: 'Delhi' },
          { location_id: 'SYN-LOC-DG02', name: 'Daryaganj Courier Center', role: 'transit', lat: 28.6432, lon: 77.2405, activity: 155, type: 'Dispatch Office', district: 'Central Delhi', state: 'Delhi' },
          { location_id: 'SYN-LOC-PG03', name: 'Paharganj Hotel Safehouse', role: 'pickup', lat: 28.6448, lon: 77.2167, activity: 130, type: 'Transit Lodging', district: 'Central Delhi', state: 'Delhi' },
          { location_id: 'SYN-LOC-ND05', name: 'New Delhi Railway Yard', role: 'destination', lat: 28.6428, lon: 77.2195, activity: 180, type: 'Logistics Transfer', district: 'New Delhi', state: 'Delhi' }
        ],
        corridors: [
          { from: 'SYN-LOC-SR04', to: 'SYN-LOC-DG02' },
          { from: 'SYN-LOC-DG02', to: 'SYN-LOC-RF01' },
          { from: 'SYN-LOC-PG03', to: 'SYN-LOC-RF01' },
          { from: 'SYN-LOC-DG02', to: 'SYN-LOC-ND05' }
        ]
      },
      deepAnalysis: {
        corpus: 'redfort',
        llm: 'configured',
        headline: {
          intermediary: {
            person_id: 'SYN-P-000777',
            name: 'Aslam Khaleel Bhat',
            degree: 29,
            cdr_contacts: 274,
            composite_hub_score: 0.95,
            appears_in_documents: false
          },
          consolidation: {
            account: 'SYN-AC-882190',
            in_count: 142,
            out_count: 3,
            in_volume: 48500000,
            net: 46900000,
            ratio: 47.3
          }
        },
        sections: {
          graph: { nodes: 186, edges: 412, communities: 7, density: 0.0238 },
          timeline: { total: 442, days: 60, summary: 'Communication and financial consolidation activities exhibit tight temporal synchronization prior to major incident dates.' },
          cross_case: [
            { case_id: 'CASE_P', case_name: 'Hawala & Financial Consolidation', nodes: 98, top_intermediary: 'Aslam Khaleel Bhat' },
            { case_id: 'CASE_T', case_name: 'Conspiracy & Operational Cells', nodes: 114, top_intermediary: 'Handler Ghazi' }
          ],
          integrity_text: 'Sealed audit ledger passed 100% hash consistency. Tamper check detected 3 seeded entries in test audit, 0 in operational ledger.'
        },
        passes: ['graph_analysis', 'financial_consolidation', 'timeline_sequence', 'cross_case_bridge', 'integrity_check', 'synthesis'],
        narrative: 'Structural graph analysis isolates SYN-P-000777 (Aslam Khaleel Bhat) as the highest composite betweenness broker in the network. Despite zero appearances in official FIR filings or documentation, Bhat maintains 274 call records and holds exclusive control over hawala collection account ACC-882190.',
        report: '=== REDFORT DETERMINISTIC INTELLIGENCE REPORT ===\nCorpus: Red Fort / Terror Network (11,558 records)\nTopological Hub: SYN-P-000777 (Score: 0.95, Degree: 29, CDR: 274)\nFinancial Hub: Account SYN-AC-882190 (Inflow: INR 4,85,00,000 across 142 transfers)\nOperational Channel: Hawala (INR 2.85 Cr) + Wire (INR 2.0 Cr)\nTamper Check: PASS (100% hash chain integrity verified)'
      }
    }
  },

  entityCards: {
    'SYN-P-000777': {
      person_id: 'SYN-P-000777',
      name: 'Aslam Khaleel Bhat',
      aliases: ['Khaleel', 'Bhat Sahab', 'B-77'],
      appears_in_documents: false,
      communication: { count: 274 },
      financial: { count: 142 },
      documents: { count: 0, records: [] },
      movement: { count: 18 }
    },
    'SYN-P-000112': {
      person_id: 'SYN-P-000112',
      name: 'Handler Ghazi',
      aliases: ['Commander G', 'Abu Talha'],
      appears_in_documents: true,
      communication: { count: 235 },
      financial: { count: 48 },
      documents: {
        count: 3,
        records: [
          { type: 'INTERCEPT_TRANSCRIPT', snippet: 'Intercept ref: direct orders issued regarding courier parcel pickup at Daryaganj.' },
          { type: 'CHARGESHEET_SUPPL', snippet: 'Named in supplementary chargesheet under Section 120B/121A IPC.' }
        ]
      },
      movement: { count: 14 }
    },
    'SYN-P-000014': {
      person_id: 'SYN-P-000014',
      name: 'Mohanlal Verma',
      aliases: ['M.L.', 'Masterji'],
      appears_in_documents: false,
      communication: { count: 186 },
      financial: { count: 94 },
      documents: { count: 0, records: [] },
      movement: { count: 22 }
    },
    'SYN-P-000123': {
      person_id: 'SYN-P-000123',
      name: 'Suresh Meena',
      aliases: ['Surya'],
      appears_in_documents: true,
      communication: { count: 142 },
      financial: { count: 32 },
      documents: {
        count: 2,
        records: [
          { type: 'FIR_EXTRACT', snippet: 'Mentioned as driver/courier coordinator for Bolero vehicle RJ-17-UA-4401.' }
        ]
      },
      movement: { count: 19 }
    },
    'SYN-AC-882190': {
      person_id: 'SYN-AC-882190',
      name: 'Consolidation Ledger Account',
      aliases: ['Channel Alpha ACC'],
      appears_in_documents: true,
      communication: { count: 0 },
      financial: { count: 142 },
      documents: {
        count: 1,
        records: [{ type: 'BANK_AUDIT', snippet: 'Sealed ledger confirms ₹4.85 Cr cumulative deposit volume without downstream retail distribution.' }]
      },
      movement: { count: 0 }
    },
    'SYN-AC-441209': {
      person_id: 'SYN-AC-441209',
      name: 'Transport Operating Account',
      aliases: ['Jhalawar Coop Pool'],
      appears_in_documents: true,
      communication: { count: 0 },
      financial: { count: 94 },
      documents: {
        count: 1,
        records: [{ type: 'AUDIT_NOTE', snippet: 'Account received multiple cash tranches from transit agents across Rajasthan-MP border.' }]
      },
      movement: { count: 0 }
    }
  },

  async getHealth() {
    await new Promise(r => setTimeout(r, 40));
    return {
      status: 'ok',
      llm: 'configured (OpenAI-compatible OmniRoute)',
      records: 31832
    };
  },

  async getCorpora() {
    await new Promise(r => setTimeout(r, 40));
    return this.corporaList;
  },

  async getCaseGraph(caseKey) {
    await new Promise(r => setTimeout(r, 50));
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    return this.datasets[k].graph;
  },

  async getCaseFinancial(caseKey) {
    await new Promise(r => setTimeout(r, 50));
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    return this.datasets[k].financial;
  },

  async getCaseTimeline(caseKey, limit = 200) {
    await new Promise(r => setTimeout(r, 50));
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    return this.datasets[k].timeline;
  },

  async getCaseGeo(caseKey) {
    await new Promise(r => setTimeout(r, 50));
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    return this.datasets[k].geo;
  },

  async getEntityEvidence(caseKey, entityId) {
    await new Promise(r => setTimeout(r, 50));
    const id = decodeURIComponent(entityId || '');
    if (this.entityCards[id]) {
      return this.entityCards[id];
    }
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    const node = (this.datasets[k].graph.nodes || []).find(n => n.id === id);
    if (node) {
      return {
        person_id: node.id,
        name: node.name,
        aliases: [],
        appears_in_documents: true,
        communication: { count: (node.degree || 1) * 4 },
        financial: { count: 3 },
        documents: { count: 1, records: [{ type: 'RECORD', snippet: `Entity indexed with degree ${node.degree || 0}.` }] },
        movement: { count: 2 }
      };
    }
    return { error: 'NOT_FOUND', detail: 'Entity not indexed as an entity card.' };
  },

  async submitQuery(caseKey, question, focusEntityId) {
    await new Promise(r => setTimeout(r, 400));
    const q = (question || '').toLowerCase();
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';

    if (q.includes('bridge') || q.includes('who') || q.includes('intermediary') || q.includes('connected')) {
      if (k === 'redfort') {
        return {
          claims: [{
            claim: 'Aslam Khaleel Bhat (SYN-P-000777) is the covert intermediary connecting financial and operational cells.',
            confidence: 0.95,
            reasoning: 'Highest CDR degree (274) coupled with sole authority over consolidation account ACC-882190. Completely absent from official documentation.',
            evidence: ['EV-RF-0112', 'EV-RF-0882', 'SYN-P-000777', 'SYN-AC-882190']
          }],
          tool_calls: ['graph_metrics', 'financial_consolidation', 'audit_hash_verify'],
          narrative: 'Aslam Khaleel Bhat (SYN-P-000777) is identified with 95% confidence as the hidden bridge. Parallel call graphs and financial consolidation verify his role as the master orchestrator.'
        };
      } else {
        return {
          claims: [{
            claim: 'Mohanlal Verma (SYN-P-000014) operates as the primary structural bridge in the network.',
            confidence: 0.91,
            reasoning: 'Verma has 186 CDR links and controls recruitment-to-transit coordination without appearing in documentary records.',
            evidence: ['EV-JH-0101', 'EV-JH-0104', 'SYN-P-000014', 'SYN-AC-441209']
          }],
          tool_calls: ['graph_metrics', 'cdr_degree_analysis', 'document_entity_scan'],
          narrative: 'Investigative graph analysis identifies Mohanlal Verma as the linchpin. Though deliberately absent from written FIR records, communication flow patterns firmly establish his centrality.'
        };
      }
    }

    if (q.includes('money') || q.includes('financial') || q.includes('trail') || q.includes('cash')) {
      if (k === 'redfort') {
        return {
          claims: [{
            claim: 'Centralized hawala absorption totaling ₹4,85,00,000 into account SYN-AC-882190.',
            confidence: 0.96,
            reasoning: '142 inbound transfers from 3 separate foreign and domestic channels with near-zero dispersal (ratio 47.3).',
            evidence: ['EV-RF-0910', 'EV-RF-0882', 'SYN-AC-882190']
          }],
          tool_calls: ['trace_money', 'hawala_ledger_walk'],
          narrative: 'The money trail establishes aggressive one-directional consolidation into ACC-882190, serving as the financial reservoir for operational logistics.'
        };
      } else {
        return {
          claims: [{
            claim: 'Funds consolidate in account SYN-AC-441209 with ₹1,48,50,000 total volume.',
            confidence: 0.93,
            reasoning: '94 inbound cash deposits compared to only 3 disbursements indicate centralized capital absorption for trafficking operations.',
            evidence: ['EV-JH-0955', 'EV-JH-0202', 'SYN-AC-441209']
          }],
          tool_calls: ['trace_money', 'consolidation_detect'],
          narrative: 'Financial audit traces continuous cash inflows routed from local pickup desks towards central operating account SYN-AC-441209.'
        };
      }
    }

    if (q.includes('timeline') || q.includes('events') || q.includes('time') || q.includes('when')) {
      if (k === 'redfort') {
        return {
          claims: [{
            claim: 'Coordinated sequence of foreign training, fund injection, and reconnaissance.',
            confidence: 0.94,
            reasoning: 'Hawala deposits immediately preceded encrypted communication bursts and on-site reconnaissance near the Red Fort perimeter.',
            evidence: ['EV-RF-1001', 'EV-RF-0910', 'EV-RF-0112']
          }],
          tool_calls: ['get_timeline', 'temporal_alignment'],
          narrative: 'Chronological timeline mapping connects overseas transit clearance directly to subsequent domestic surveillance hits.'
        };
      } else {
        return {
          claims: [{
            claim: 'Timeline reveals synchronized communication surges preceding highway transport movements.',
            confidence: 0.89,
            reasoning: 'Pre-transit calls peak between 24-48 hours before vehicle checkpoint detections along NH-52.',
            evidence: ['EV-JH-1022', 'EV-JH-1011', 'EV-JH-0104']
          }],
          tool_calls: ['get_timeline', 'event_cluster'],
          narrative: 'Event sequence analysis confirms tight coupling between recruitment calls, cash deposits, and highway vehicle transits.'
        };
      }
    }

    return {
      claims: [{
        claim: `Evidence analysis regarding "${question}" indicates verified structural connections within the active case network.`,
        confidence: 0.88,
        reasoning: 'Cross-layer correlation verifies high structural coherence within the active corpus.',
        evidence: [k === 'redfort' ? 'SYN-P-000777' : 'SYN-P-000014']
      }],
      tool_calls: ['search_entity', 'get_connections'],
      narrative: `Deterministic query pass completed across active corpora tables for query: "${question}".`
    };
  },

  async runDeepAnalysis(caseKey, question) {
    await new Promise(r => setTimeout(r, 600));
    const k = caseKey in this.datasets ? caseKey : 'jhalawar';
    const rep = JSON.parse(JSON.stringify(this.datasets[k].deepAnalysis));
    if (question) {
      rep.qa = {
        question: question,
        claims: [
          {
            claim: `Analytic findings address: "${question}"`,
            confidence: 0.94,
            reasoning: 'Verified against all 5 deterministic algorithmic passes.'
          }
        ],
        narrative: `In response to the investigator question regarding "${question}", the deep pipeline synthesized graph degree, financial absorption, and timeline proximity without assumption.`
      };
    }
    return rep;
  }
};

// Register default adapter automatically
if (typeof DataAdapter !== 'undefined') {
  DataAdapter.setProvider(DefaultDataAdapter);
}

if (typeof window !== 'undefined') {
  window.DefaultDataAdapter = DefaultDataAdapter;
}
if (typeof globalThis !== 'undefined') {
  globalThis.DefaultDataAdapter = DefaultDataAdapter;
}
