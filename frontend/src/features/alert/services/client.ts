import { environment } from '../../../services/environment';
import { requestJson } from '../../market/services/http';
import type {
  AlertReaction,
  AlertResponse,
  MonitoringRuntimeStatusResponse,
  PositionMonitoringHealthResponse,
} from '../types/api';

const baseUrl = `${environment.apiBaseUrl}/api/v1/alerts`;
const monitoringBaseUrl = `${environment.apiBaseUrl}/api/v1/position-monitoring`;

export const alertApiClient = {
  monitoringRuntime: (signal?: AbortSignal): Promise<MonitoringRuntimeStatusResponse> =>
    requestJson<MonitoringRuntimeStatusResponse>(`${monitoringBaseUrl}/runtime/status`, { signal }),

  forTrade: (tradeId: string, signal?: AbortSignal): Promise<AlertResponse[]> =>
    requestJson<AlertResponse[]>(`${baseUrl}/trades/${encodeURIComponent(tradeId)}`, { signal }),

  react: async (
    tradeId: string,
    alertId: string,
    kind: AlertReaction['kind'],
  ): Promise<AlertReaction> => {
    const receipt = await requestJson<AlertReaction>(
      `${baseUrl}/trades/${encodeURIComponent(tradeId)}/${encodeURIComponent(alertId)}/reactions`,
      { method: 'POST', body: { kind } },
    );
    if (
      receipt?.kind !== kind ||
      typeof receipt.recorded_at !== 'string' ||
      !Number.isFinite(Date.parse(receipt.recorded_at))
    ) {
      throw new Error('Bestätigung der Rückmeldung fehlt oder ist ungültig.');
    }
    return receipt;
  },

  monitoringHealth: (
    tradeId: string,
    signal?: AbortSignal,
  ): Promise<PositionMonitoringHealthResponse> =>
    requestJson<PositionMonitoringHealthResponse>(
      `${monitoringBaseUrl}/trades/${encodeURIComponent(tradeId)}/health`,
      { signal },
    ),
};
