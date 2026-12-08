// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import type { DevicePoint } from '@/api/types/devicePoints';
import { DeletePointDialog } from '@/features/devices/components/DeletePointDialog';

const ACTIVE = { id: 1, name: 'soc', deleted_at: null } as unknown as DevicePoint;
const SOFT_DELETED = { id: 2, name: 'power', deleted_at: '2026-12-01T00:00:00Z' } as unknown as DevicePoint;

function renderDialog(point: DevicePoint | null) {
  const onDelete = vi.fn();
  const onClose = vi.fn();
  const rendered = render(<DeletePointDialog point={point} isDeleting={false} onDelete={onDelete} onClose={onClose} />);
  return { ...rendered, onDelete, onClose };
}

describe('DeletePointDialog', () => {
  it('soft-deletes an active point at once; a permanent delete needs the checkbox', () => {
    const { onDelete } = renderDialog(ACTIVE);
    expect(screen.getByText('Delete "soc"?')).toBeTruthy();

    const permanent = screen.getByRole('button', { name: 'Permanently Delete' }) as HTMLButtonElement;
    expect(permanent.disabled).toBe(true);

    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    expect(onDelete).toHaveBeenLastCalledWith(ACTIVE, 'soft');

    fireEvent.click(screen.getByRole('checkbox'));
    expect(permanent.disabled).toBe(false);
    fireEvent.click(permanent);
    expect(onDelete).toHaveBeenLastCalledWith(ACTIVE, 'hard');
  });

  it('offers only a permanent delete for a soft-deleted point', () => {
    renderDialog(SOFT_DELETED);
    expect(screen.getByText(/already soft-deleted/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Delete' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Permanently Delete' })).toBeTruthy();
  });

  it('starts unconfirmed again for the next point', () => {
    const { rerender, onDelete, onClose } = renderDialog(ACTIVE);
    fireEvent.click(screen.getByRole('checkbox'));
    rerender(<DeletePointDialog point={SOFT_DELETED} isDeleting={false} onDelete={onDelete} onClose={onClose} />);
    expect((screen.getByRole('button', { name: 'Permanently Delete' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('is closed without a point', () => {
    renderDialog(null);
    expect(screen.queryByRole('alertdialog')).toBeNull();
  });
});
