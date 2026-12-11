/* ============================================================
   AEGIS UI/UX — Data Adapter Interface Specification
   This contract separates the presentation layer from the data source.
   To connect this UI to another backend/API, implement this interface
   and call: DataAdapter.setProvider(myCustomAdapter);
   ============================================================ */
'use strict';

/**
 * @typedef {Object} SystemHealth
 * @property {string} status - Health status ('ok', etc.)
 * @property {string} llm - Status of AI/synthesis ('configured' | 'offline')
 * @property {number} records - Total record count indexed across system
 */

/**
 * @typedef {Object} CorpusMetadata
 * @property {string} key - Unique corpus identifier (e.g. 'jhalawar', 'redfort')
 * @property {string} name - Display title
 * @property {string} desc - Investigative summary
 * @property {string} division - Investigating agency / division
 * @property {string} scope - Case file identifiers
 * @property {number} total_records - Number of records
 */

/**
 * @typedef {Object} GraphNode
 * @property {string} id - Entity ID (e.g. 'SYN-P-000777')
 * @property {string} [name] - Person/entity title
 * @property {number} degree - Number of connections
 */

/**
 * @typedef {Object} GraphEdge
 * @property {string} a - Source entity ID
 * @property {string} b - Target entity ID
 * @property {string} kind - Typed relationship label
 * @property {string[]} [evidence] - Associated evidence IDs
 */

/**
 * @typedef {Object} IntermediaryCandidate
 * @property {string} person_id - Entity ID
 * @property {string} name - Person name
 * @property {number} degree - Degree centrality
 * @property {number} cdr_contacts - Communication contact count
 * @property {number} composite_hub_score - Calculated composite score (0-1)
 * @property {boolean} appears_in_documents - Whether present in documentary evidence
 */

/**
 * @typedef {Object} CaseGraphData
 * @property {Object} metrics - Graph metrics
 * @property {number} metrics.nodes - Entity count
 * @property {number} metrics.edges - Connection count
 * @property {number} metrics.n_communities - Detected clusters
 * @property {IntermediaryCandidate[]} metrics.candidate_intermediaries - Ranked hubs
 * @property {GraphNode[]} nodes - Entity nodes
 * @property {GraphEdge[]} edges - Connections
 */

/**
 * @typedef {Object} ConsolidationAccount
 * @property {string} account - Account identifier
 * @property {number} in_count - Number of inbound credits
 * @property {number} out_count - Number of outbound debits
 * @property {number} in_volume - Total inbound amount in INR
 * @property {number} [net] - Net absorbed position
 * @property {number} [ratio] - In/out ratio
 */

/**
 * @typedef {Object} FinancialFlow
 * @property {string} from - Source entity/account
 * @property {string} to - Destination entity/account
 * @property {number} total - Volume in INR
 * @property {number} n - Transaction count
 */

/**
 * @typedef {Object} CaseFinancialData
 * @property {number} total_volume - Total currency volume
 * @property {number} total_transactions - Total transaction count
 * @property {Object.<string, number>} channels - Volume by channel (HAWALA, WIRE, CASH, etc.)
 * @property {ConsolidationAccount[]} consolidation_accounts - Flagged consolidation accounts
 * @property {FinancialFlow[]} top_flows - Ranked fund flows
 */

/**
 * @typedef {Object} TimelineEvent
 * @property {string} id - Event / Evidence ID
 * @property {string} ts - ISO timestamp
 * @property {string} type - Event category (call, transaction, vehicle, cctv, etc.)
 * @property {string} description - Event description
 * @property {string} source - Originating registry / telco / sensor
 * @property {string[]} entities - Associated entity IDs
 * @property {number} sort - Numeric Unix timestamp or sort index
 */

/**
 * @typedef {Object} CaseTimelineData
 * @property {number} total - Total event count
 * @property {number} returned - Returned event count in pass
 * @property {TimelineEvent[]} events - Sorted events
 */

/**
 * @typedef {Object} GeoPoint
 * @property {string} location_id - Location ID
 * @property {string} name - Location label
 * @property {string} role - Role type ('origin' | 'destination' | 'transit' | 'hub' | 'pickup' | 'drop')
 * @property {number} lat - Latitude
 * @property {number} lon - Longitude
 * @property {number} activity - Activity records count
 * @property {string} type - Location category
 * @property {string} district - District
 * @property {string} state - State / Province
 */

/**
 * @typedef {Object} GeoCorridor
 * @property {string} from - Source location ID
 * @property {string} to - Target location ID
 */

/**
 * @typedef {Object} CaseGeoData
 * @property {number} mappable - Count of mapped coordinates
 * @property {number} total_locations - Total location entries
 * @property {GeoPoint[]} points - Geographic coordinates
 * @property {GeoCorridor[]} corridors - Transit corridor paths
 */

/**
 * @typedef {Object} EntityEvidenceBundle
 * @property {string} person_id - Target entity ID
 * @property {string} [name] - Legal / known name
 * @property {string[]} [aliases] - Aliases and street names
 * @property {boolean} appears_in_documents - Documentary verification status
 * @property {{ count: number }} communication - Communication records summary
 * @property {{ count: number }} financial - Financial transactions summary
 * @property {{ count: number, records: Array<{ type: string, snippet: string }> }} documents - Document mentions
 * @property {{ count: number }} movement - Movement / travel records
 */

/**
 * @typedef {Object} QueryClaim
 * @property {string} claim - Concise finding claim
 * @property {number} confidence - Confidence metric (0.00 to 1.00)
 * @property {string} [reasoning] - Analytical justification
 * @property {string[]} [evidence] - Evidence references
 * @property {string[]} [conflicting] - Conflicting or unverified points
 */

/**
 * @typedef {Object} QueryResult
 * @property {QueryClaim[]} claims - Evidence-backed findings
 * @property {string[]} tool_calls - Executed analytic tools
 * @property {string} narrative - Synthesized narrative
 */

/**
 * @typedef {Object} DeepAnalysisReport
 * @property {string} corpus - Corpus key
 * @property {string} llm - Engine mode description
 * @property {Object} headline - Topline findings (intermediary & consolidation)
 * @property {Object} sections - Structural sections (graph, timeline, cross_case, integrity_text)
 * @property {string[]} passes - Analytic pass markers
 * @property {string} narrative - Synthesis narrative
 * @property {string} report - Full raw deterministic report text
 * @property {Object} [qa] - Optional question/answer response
 */

/**
 * Global DataAdapter dispatcher.
 * Acts as the bridge between UI components and the active data provider.
 */
const DataAdapter = {
  /** @type {Object|null} */
  _provider: null,

  /**
   * Register a custom data provider.
   * @param {Object} provider - Implementation of the DataAdapter contract
   */
  setProvider(provider) {
    this._provider = provider;
  },

  /**
   * Retrieve active data provider.
   * @returns {Object}
   */
  getProvider() {
    if (!this._provider) {
      throw new Error('DataAdapter: No data provider registered.');
    }
    return this._provider;
  },

  getHealth: () => DataAdapter.getProvider().getHealth(),
  getCorpora: () => DataAdapter.getProvider().getCorpora(),
  getCaseGraph: (caseKey) => DataAdapter.getProvider().getCaseGraph(caseKey),
  getCaseFinancial: (caseKey) => DataAdapter.getProvider().getCaseFinancial(caseKey),
  getCaseTimeline: (caseKey, limit) => DataAdapter.getProvider().getCaseTimeline(caseKey, limit),
  getCaseGeo: (caseKey) => DataAdapter.getProvider().getCaseGeo(caseKey),
  getEntityEvidence: (caseKey, entityId) => DataAdapter.getProvider().getEntityEvidence(caseKey, entityId),
  submitQuery: (caseKey, question, focusEntityId) => DataAdapter.getProvider().submitQuery(caseKey, question, focusEntityId),
  runDeepAnalysis: (caseKey, question) => DataAdapter.getProvider().runDeepAnalysis(caseKey, question),

  // Neo4j Endpoints
  getNeo4jSchema: () => DataAdapter.getProvider().getNeo4jSchema(),
  getNeo4jOverview: () => DataAdapter.getProvider().getNeo4jOverview(),
  queryNeo4j: (query, mode, corpus) => DataAdapter.getProvider().queryNeo4j(query, mode, corpus),
  getNeighborhood: (caseKey, personId, depth) => DataAdapter.getProvider().getNeighborhood(caseKey, personId, depth),

  // Auth Endpoints
  login: (username, password) => DataAdapter.getProvider().login(username, password),
  logout: () => DataAdapter.getProvider().logout(),
  getMe: () => DataAdapter.getProvider().getMe(),
  refreshToken: () => DataAdapter.getProvider().refreshToken(),
  changePassword: (oldPw, newPw) => DataAdapter.getProvider().changePassword(oldPw, newPw),

  // Admin Endpoints
  getAdminHealth: () => DataAdapter.getProvider().getAdminHealth(),
  getAdminUsers: () => DataAdapter.getProvider().getAdminUsers(),
  createAdminUser: (userData) => DataAdapter.getProvider().createAdminUser(userData),
  deactivateAdminUser: (userId) => DataAdapter.getProvider().deactivateAdminUser(userId),
  getAdminAudit: (offset, limit, filters) => DataAdapter.getProvider().getAdminAudit(offset, limit, filters),
  getAdminSignals: () => DataAdapter.getProvider().getAdminSignals(),
  getAdminBlockchain: () => DataAdapter.getProvider().getAdminBlockchain(),
  verifyAdminBlock: (blockId) => DataAdapter.getProvider().verifyAdminBlock(blockId),
  commitAdminBlock: () => DataAdapter.getProvider().commitAdminBlock(),
  getAdminSessions: () => DataAdapter.getProvider().getAdminSessions(),
  terminateAdminSession: (sessionId) => DataAdapter.getProvider().terminateAdminSession(sessionId)
};

// Global export
if (typeof window !== 'undefined') {
  window.DataAdapter = DataAdapter;
}
if (typeof globalThis !== 'undefined') {
  globalThis.DataAdapter = DataAdapter;
}
