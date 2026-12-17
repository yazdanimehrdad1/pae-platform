import type { components as BackendOtComponents } from '@contracts/backend-ot';
import type { components as IntelliGatewayComponents } from '@contracts/intelli-gateway';

// Wire types: generated from the contracts, never hand-written. Every service with an audit log
// serves the same AuditEvent shape (checked by the root `make contracts-check`), so the page merges
// them as one type; the assignments below fail the typecheck if the two generated types drift.
export type AuditEvent = BackendOtComponents['schemas']['AuditEvent'];
export type AuditEventsPage = BackendOtComponents['schemas']['AuditEventsPage'];

type GatewayAuditEventsPage = IntelliGatewayComponents['schemas']['AuditEventsPage'];
export type SameAuditShape = [GatewayAuditEventsPage, AuditEventsPage] extends [AuditEventsPage, GatewayAuditEventsPage]
  ? true
  : never;
export const AUDIT_SHAPES_MATCH: SameAuditShape = true;
