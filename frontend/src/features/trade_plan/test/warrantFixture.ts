import type { WarrantResponse } from '../../product/types/api';

export function warrantFixture(underlyingId: string, id = 'warrant-a'): WarrantResponse {
  return {
    id,
    underlying_id: underlyingId,
    display_name: `Synthetischer Schein ${id}`,
    isin: id === 'warrant-a' ? 'DE000SYN0001' : 'DE000SYN0002',
    wkn: null,
    issuer_id: 'synthetic-issuer',
    workspace_id: 'synthetic-workspace',
    lifecycle_status: 'ACTIVE',
    product_family: 'WARRANT',
    version: 1,
    created_at: '2026-09-01T10:00:00Z',
    updated_at: '2026-09-01T10:00:00Z',
  };
}
