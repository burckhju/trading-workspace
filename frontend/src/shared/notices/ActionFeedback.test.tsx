import { render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { ActionFeedback } from './ActionFeedback';

it('shows a labelled error and brings an offscreen action result into view without moving focus', () => {
  const scroll = vi.fn();
  const original = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'scrollIntoView');
  HTMLElement.prototype.scrollIntoView = scroll;
  const rect = vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue({
    top: 2000,
    bottom: 2100,
    left: 0,
    right: 100,
    width: 100,
    height: 100,
    x: 0,
    y: 2000,
    toJSON: () => ({}),
  });
  try {
    const view = render(
      <>
        <input aria-label="Preis" />
        <ActionFeedback kind="error" message="Ungültiger Preis" />
      </>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Bitte prüfen');
    expect(screen.getByRole('alert')).toHaveTextContent('Ungültiger Preis');
    expect(scroll).toHaveBeenCalledWith({ block: 'center', inline: 'nearest', behavior: 'auto' });
    screen.getByLabelText('Preis').focus();
    view.rerender(
      <>
        <input aria-label="Preis" />
        <ActionFeedback kind="error" message="Bitte Preis prüfen" />
      </>,
    );
    expect(screen.getByLabelText('Preis')).toHaveFocus();
  } finally {
    rect.mockRestore();
    if (original) Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', original);
    else Reflect.deleteProperty(HTMLElement.prototype, 'scrollIntoView');
  }
});
