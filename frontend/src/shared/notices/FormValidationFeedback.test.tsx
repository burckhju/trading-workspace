import { fireEvent, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { FormValidationFeedback } from './FormValidationFeedback';

it('lists invalid controls with German guidance, without submitting, and clears after correction', async () => {
  const submit = vi.fn((event: React.FormEvent) => event.preventDefault());
  const user = userEvent.setup();
  render(
    <>
      <form onSubmit={submit}>
        <label>
          Währung
          <input required pattern="[A-Z]{3}" />
        </label>
        <label>
          Menge
          <input required type="number" min="1" defaultValue="0" />
        </label>
        <button>Speichern</button>
      </form>
      <FormValidationFeedback />
    </>,
  );
  await user.click(screen.getByRole('button', { name: 'Speichern' }));
  expect(submit).not.toHaveBeenCalled();
  const notice = screen.getByRole('alert');
  expect(notice).toHaveTextContent('Währung: Bitte ausfüllen oder auswählen.');
  expect(notice).toHaveTextContent('Menge: Der Wert muss mindestens 1 betragen.');
  await user.click(screen.getByRole('button', { name: 'Zum ersten Feld' }));
  expect(screen.getByLabelText('Währung')).toHaveFocus();
  await user.type(screen.getByLabelText('Währung'), 'EUR');
  expect(notice).not.toHaveTextContent('Währung:');
  fireEvent.input(screen.getByLabelText('Menge'), { target: { value: '5' } });
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  await user.click(screen.getByRole('button', { name: 'Speichern' }));
  expect(submit).toHaveBeenCalledTimes(1);
});

it('can be dismissed and only a new invalid attempt reopens it', async () => {
  const user = userEvent.setup();
  render(
    <>
      <form>
        <label>
          Preis
          <input required />
        </label>
        <button>Speichern</button>
      </form>
      <FormValidationFeedback />
    </>,
  );
  const save = screen.getByRole('button', { name: 'Speichern' });
  await user.click(save);
  await user.click(
    within(screen.getByRole('region', { name: 'Eingabeprüfung' })).getByRole('button', {
      name: 'Hinweis schließen',
    }),
  );
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  await user.click(save);
  expect(screen.getByRole('alert')).toHaveTextContent('Preis:');
});
