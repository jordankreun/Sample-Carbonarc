import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { describe, expect, it } from 'vitest';
import Pager, { usePaged } from '../components/Pager.jsx';

const ITEMS = Array.from({ length: 23 }, (_, i) => `task ${i + 1}`);

function Harness({ items = ITEMS }) {
  const [filter, setFilter] = useState('a');
  const { items: shown, pager } = usePaged(items, filter);
  return (
    <>
      <ul>{shown.map((t) => <li key={t}>{t}</li>)}</ul>
      <Pager label="Tasks" {...pager} />
      <button onClick={() => setFilter('b')}>change filter</button>
    </>
  );
}

describe('pagination', () => {
  it('defaults to 10 per page and pages forward and back', async () => {
    render(<Harness />);
    expect(screen.getAllByRole('listitem')).toHaveLength(10);
    expect(screen.getByText('1–10 of 23')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous page' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    expect(screen.getByText('21–23 of 23')).toBeInTheDocument();
    expect(screen.getAllByRole('listitem')).toHaveLength(3);
    expect(screen.getByRole('button', { name: 'Next page' })).toBeDisabled();
  });

  it('page size goes from 10 up to 50 and resets to page 1', async () => {
    render(<Harness />);
    const options = screen.getAllByRole('option').map((o) => o.textContent);
    expect(options[0]).toBe('10');
    expect(options.at(-1)).toBe('50');
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    await userEvent.selectOptions(screen.getByRole('combobox'), '20');
    expect(screen.getByText('1–20 of 23')).toBeInTheDocument();
  });

  it('returns to page 1 when the filter changes', async () => {
    render(<Harness />);
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    await userEvent.click(screen.getByRole('button', { name: 'change filter' }));
    expect(screen.getByText('1–10 of 23')).toBeInTheDocument();
  });

  it('is hidden when everything fits on one page', () => {
    render(<Harness items={ITEMS.slice(0, 10)} />);
    expect(screen.queryByRole('navigation')).not.toBeInTheDocument();
  });

  it('stays in range when the list shrinks', async () => {
    const { rerender } = render(<Harness />);
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    await userEvent.click(screen.getByRole('button', { name: 'Next page' }));
    rerender(<Harness items={ITEMS.slice(0, 15)} />);
    expect(screen.getByText('11–15 of 15')).toBeInTheDocument();
  });
});
