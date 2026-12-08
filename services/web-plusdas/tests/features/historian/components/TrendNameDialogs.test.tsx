// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { CreateTrendDialog, DeleteTrendDialog, RenameTrendDialog } from '@/features/historian/components/TrendNameDialogs';
import { MAX_TRENDS } from '@/features/historian/hooks/useTrendCollection';

const nameInput = () => screen.getByLabelText('Trend Name') as HTMLInputElement;
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement;

describe('CreateTrendDialog', () => {
  it('creates the typed name, then clears and closes', async () => {
    const onCreate = vi.fn().mockResolvedValue(true);
    const onOpenChange = vi.fn();
    render(<CreateTrendDialog open onOpenChange={onOpenChange} trendCount={1} onCreate={onCreate} />);
    expect(button('Create Trend').disabled).toBe(true);
    fireEvent.change(nameInput(), { target: { value: 'Power' } });
    expect(screen.getByText('5/15')).toBeTruthy();
    fireEvent.click(button('Create Trend'));
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false));
    expect(onCreate).toHaveBeenCalledWith('Power');
    expect(nameInput().value).toBe('');
  });

  it('stays open with the name when the trend is refused', async () => {
    const onCreate = vi.fn().mockResolvedValue(false);
    const onOpenChange = vi.fn();
    render(<CreateTrendDialog open onOpenChange={onOpenChange} trendCount={1} onCreate={onCreate} />);
    fireEvent.change(nameInput(), { target: { value: 'Power' } });
    fireEvent.keyDown(nameInput(), { key: 'Enter' });
    await waitFor(() => expect(onCreate).toHaveBeenCalledWith('Power'));
    expect(onOpenChange).not.toHaveBeenCalled();
    expect(nameInput().value).toBe('Power');
  });

  it('cannot create past the maximum', () => {
    render(<CreateTrendDialog open onOpenChange={vi.fn()} trendCount={MAX_TRENDS} onCreate={vi.fn()} />);
    fireEvent.change(nameInput(), { target: { value: 'Power' } });
    expect(button('Create Trend').disabled).toBe(true);
  });
});

describe('RenameTrendDialog', () => {
  it("opens with the trend's name and saves the new one", () => {
    const onRename = vi.fn().mockReturnValue(true);
    const onClose = vi.fn();
    render(<RenameTrendDialog trend={{ id: '1', name: 'Old', points: [] }} onClose={onClose} onRename={onRename} />);
    expect(nameInput().value).toBe('Old');
    fireEvent.change(nameInput(), { target: { value: 'New' } });
    fireEvent.click(button('Save Changes'));
    expect(onRename).toHaveBeenCalledWith('1', 'New');
    expect(onClose).toHaveBeenCalled();
  });

  it('stays open when the name is refused, and cannot save an empty one', () => {
    const onRename = vi.fn().mockReturnValue(false);
    const onClose = vi.fn();
    render(<RenameTrendDialog trend={{ id: '1', name: 'Old', points: [] }} onClose={onClose} onRename={onRename} />);
    fireEvent.click(button('Save Changes'));
    expect(onClose).not.toHaveBeenCalled();
    fireEvent.change(nameInput(), { target: { value: '  ' } });
    expect(button('Save Changes').disabled).toBe(true);
  });
});

describe('DeleteTrendDialog', () => {
  it('deletes the trend and closes', () => {
    const onDelete = vi.fn();
    const onClose = vi.fn();
    render(<DeleteTrendDialog trend={{ id: '2', name: 'PV', points: [] }} onClose={onClose} onDelete={onDelete} />);
    expect(screen.getByText(/delete "PV"\?/)).toBeTruthy();
    fireEvent.click(button('Delete'));
    expect(onDelete).toHaveBeenCalledWith('2');
    expect(onClose).toHaveBeenCalled();
  });

  it('is closed without a trend', () => {
    render(<DeleteTrendDialog trend={null} onClose={vi.fn()} onDelete={vi.fn()} />);
    expect(screen.queryByRole('alertdialog')).toBeNull();
  });
});
