export interface LeadResponsibility {
  step: string;
  lead: string;
  allowedRoles: string[];
  action: string;
  output: string;
  phase: string;
}

const LIFECYCLE_RESPONSIBILITIES: LeadResponsibility[] = [
  {
    step: '01',
    lead: 'Superintendent',
    allowedRoles: ['superintendent'],
    action:
      'Create one event for the vessel. Enter docking window, survey reason, expected off-hire, sponsor and target budget. Record existing yard arrangements.',
    output: 'Project brief',
    phase: 'Scope & Spec',
  },
  {
    step: '02',
    lead: 'Ship and shore',
    allowedRoles: ['master_ship_staff', 'project_engineer'],
    action:
      'Nominate defects, maintenance jobs, survey items, standard services and owner projects. Superintendent merges duplicates and records accepted, deferred or rejected items.',
    output: 'Reconciled register',
    phase: 'Scope & Spec',
  },
  {
    step: '03',
    lead: 'Technical team',
    allowedRoles: ['project_engineer'],
    action:
      'Write numbered jobs, price lines, supply splits, inspection points and supporting drawings. Review a sample with the ship. Freeze and issue a numbered specification revision.',
    output: 'Issued specification revision',
    phase: 'Scope & Spec',
  },
  {
    step: '04',
    lead: 'Procurement',
    allowedRoles: ['procurement'],
    action:
      'Invite yards against the same revision, circulate clarifications, record bid revisions and compare like-for-like prices. For an appointed yard, import its contracted scope and record the award basis.',
    output: 'Bid comparison & award recommendation',
    phase: 'Yard & Contracting',
  },
  {
    step: '05',
    lead: 'Budget holder',
    allowedRoles: ['budget_holder'],
    action:
      'Approve award, contract value, allowances and baseline dates. Identify owners’ costs outside the yard contract. Release purchasing and attendance requests against job references.',
    output: 'Approved baseline & released POs',
    phase: 'Yard & Contracting',
  },
  {
    step: '06',
    lead: 'Ship and yard',
    allowedRoles: ['master_ship_staff', 'shipyard_contractor'],
    action:
      'Check pre-arrival documents, materials, service attendance and schedule dependencies. Record authorised readiness decisions. Record actual arrival and dock entry separately.',
    output: 'Readiness snapshot & dock entry log',
    phase: 'Pre-Dock Spares',
  },
  {
    step: '07',
    lead: 'Superintendent',
    allowedRoles: ['superintendent'],
    action:
      'Agree daily progress with the yard. Record quantities, delays, findings, proposed changes, approvals and forecast dates. Preserve the original scope and price.',
    output: 'Daily progress report & variation log',
    phase: 'Repair Sprint',
  },
  {
    step: '08',
    lead: 'Ship and witnesses',
    allowedRoles: ['master_ship_staff', 'surveyor_witness'],
    action:
      'Record tests, failed results, rework, retests and signed acceptance. Review readiness for undocking and redelivery separately. Assign each agreed outstanding item.',
    output: 'Signed test records & redelivery punch list',
    phase: 'Undocking & Closeout',
  },
  {
    step: '09',
    lead: 'Finance and technical',
    allowedRoles: ['finance', 'project_engineer'],
    action:
      'Reconcile invoice lines and credits, issue the completion pack, review linked planned maintenance records and open warranty cases. Capture lessons for the next docking.',
    output: 'Final account, PMS handoff & warranty archive',
    phase: 'Undocking & Closeout',
  },
];

/**
 * Strictly returns ONLY the responsibilities assigned to the user's active roles.
 * Unassigned lead types are never returned to the client.
 */
export function getResponsibilitiesForRoles(userRoles: string[]): LeadResponsibility[] {
  const roleSet = new Set(userRoles);
  return LIFECYCLE_RESPONSIBILITIES.filter((item) =>
    item.allowedRoles.some((role) => roleSet.has(role))
  );
}