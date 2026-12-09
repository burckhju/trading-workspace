export function PlanWarrantIdentity({
  warrantId,
  name,
  isin,
  wkn,
}: {
  warrantId?: string | null;
  name?: string | null;
  isin?: string | null;
  wkn?: string | null;
}) {
  return (
    <div aria-label="Optionsschein des Tradeplans" className="mt-2 break-words text-sm">
      {warrantId ? (
        <p>
          Optionsschein des Plans: <strong>{name || 'Produktname nicht verfügbar'}</strong> · ISIN{' '}
          {isin || 'nicht hinterlegt'}
          {wkn ? ` · WKN ${wkn}` : ''}
        </p>
      ) : (
        <p className="text-amber-200">
          Optionsschein nicht eindeutig zugeordnet. Die Ausführungserfassung ist für diesen Plan
          gesperrt.
        </p>
      )}
    </div>
  );
}
