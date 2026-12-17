import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import App from '../src/App'
import completed from './fixtures/analysis-completed.json'
import warnings from './fixtures/analysis-warnings.json'
import failed from './fixtures/validation-failed.json'
import scenario1000 from './fixtures/scenario-1000.json'

// These fixtures are real responses saved from the FastAPI backend, so a
// change in the API shape shows up here as a failing test.

function mockFetch(status: number, body: unknown) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  )
}

async function runExample() {
  const user = userEvent.setup()
  render(<App />)
  await user.click(screen.getByRole('button', { name: 'Load example' }))
  await user.click(screen.getByRole('button', { name: /run analysis/i }))
  return user
}

describe('App', () => {
  it('starts with the method and an empty result area', () => {
    render(<App />)
    expect(screen.getByText(/stabilised flow-after-flow test/i)).toBeInTheDocument()
    expect(screen.queryByText('Summary')).not.toBeInTheDocument()
  })

  it('adds and removes test rows', async () => {
    const user = userEvent.setup()
    render(<App />)
    expect(screen.getAllByRole('button', { name: /^Remove/ })).toHaveLength(4)
    await user.click(screen.getByRole('button', { name: '+ Add test' }))
    expect(screen.getByLabelText('Gas rate for test 5')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Remove test 2' }))
    expect(screen.queryByLabelText('Gas rate for test 2')).not.toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /^Remove/ })).toHaveLength(4)
  })

  it('sends the entered values and shows the fitted results', async () => {
    const fetchMock = mockFetch(200, completed)
    await runExample()

    expect(await screen.findByText('Summary')).toBeInTheDocument()
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/analyses')
    const sent = JSON.parse(String(init?.body))
    expect(sent.observations[3]).toEqual({ test_id: '4', gas_rate_mscf_d: 6625.2, flowing_bhp_psia: 1200, use_in_fit: true })

    expect(screen.getByText('0.778')).toBeInTheDocument()
    expect(screen.getByText('6.846')).toBeInTheDocument()
    expect(screen.getByText('0.9963')).toBeInTheDocument()
    expect(screen.getByText('9,387')).toBeInTheDocument()
    expect(screen.getByText('ln q vs ln Δp²')).toBeInTheDocument()
    expect(screen.getByText(/Not an operating rate/)).toBeInTheDocument()
    expect(screen.getByText('Completed')).toBeInTheDocument()

    const table = screen.getByRole('table', { name: /measured and predicted/i })
    expect(within(table).getAllByRole('row')).toHaveLength(6)
    expect(within(table).getByText('2,578.3')).toBeInTheDocument()
    expect(within(table).getByText('\u22123.36')).toBeInTheDocument()
  })

  it('lists warnings and the limitations', async () => {
    mockFetch(200, warnings)
    await runExample()
    expect(await screen.findByText('Completed with warnings')).toBeInTheDocument()
    expect(screen.getByText(/Only 3 points in the fit/)).toBeInTheDocument()
    expect(screen.getByText(/empirical deliverability relationship/)).toBeInTheDocument()
  })

  it('shows input errors against the right test without changing values', async () => {
    mockFetch(422, failed)
    await runExample()
    expect(await screen.findByText('Input check')).toBeInTheDocument()
    expect(screen.getByText(/Test 3: flowing bottom-hole pressure \(2,050 psia\)/)).toBeInTheDocument()
    expect(screen.getByLabelText('Flowing BHP for test 3')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText('Flowing BHP for test 3')).toHaveValue('1400')
  })

  it('does not send a request when a number field holds text', async () => {
    const fetchMock = mockFetch(200, completed)
    const user = userEvent.setup()
    render(<App />)
    await user.click(screen.getByRole('button', { name: 'Load example' }))
    const rate = screen.getByLabelText('Gas rate for test 2')
    await user.clear(rate)
    await user.type(rate, '4,096')
    await user.click(screen.getByRole('button', { name: /run analysis/i }))
    expect(fetchMock).not.toHaveBeenCalled()
    expect(screen.getByText(/Test 2: gas rate must be a plain number/)).toBeInTheDocument()
    expect(rate).toHaveAttribute('aria-invalid', 'true')
  })

  it('warns when inputs change after an analysis', async () => {
    mockFetch(200, completed)
    const user = await runExample()
    await screen.findByText('Summary')
    await user.type(screen.getByLabelText('Gas rate for test 1'), '5')
    expect(screen.getByText(/Inputs changed/)).toBeInTheDocument()
  })

  it('explains when the server cannot be reached', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    await runExample()
    expect(await screen.findByRole('alert')).toHaveTextContent(/backend running on port 8000/)
  })

  it('calculates the rate at a chosen pressure with the analysed inputs', async () => {
    const fetchMock = mockFetch(200, completed)
    const user = await runExample()
    await screen.findByText('Summary')

    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify(scenario1000), { status: 200, headers: { 'Content-Type': 'application/json' } }),
    )
    await user.type(screen.getByPlaceholderText('0 to 2,000'), '1000')
    await user.click(screen.getByRole('button', { name: 'Calculate' }))

    expect(await screen.findByText('7,505')).toBeInTheDocument()
    expect(screen.getByText('Extrapolated', { selector: '.calculator__range' })).toBeInTheDocument()
    const [url, init] = fetchMock.mock.calls[1]
    expect(url).toBe('/api/scenarios')
    const sent = JSON.parse(String(init?.body))
    expect(sent.flowing_bhp_psia).toBe(1000)
    expect(sent.analysis.reservoir_pressure_psia).toBe(2000)
  })

  it('rejects a non-numeric pressure without calling the server', async () => {
    const fetchMock = mockFetch(200, completed)
    const user = await runExample()
    await screen.findByText('Summary')
    await user.type(screen.getByPlaceholderText('0 to 2,000'), '1,000')
    await user.click(screen.getByRole('button', { name: 'Calculate' }))
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(screen.queryByText('Predicted rate')).not.toBeInTheDocument()
  })

  it('downloads the PDF report under the server file name', async () => {
    const fetchMock = mockFetch(200, completed)
    const user = await runExample()
    await screen.findByText('Summary')

    fetchMock.mockResolvedValueOnce(
      new Response('%PDF-1.4', {
        status: 200,
        headers: { 'Content-Type': 'application/pdf', 'Content-Disposition': 'attachment; filename="SYN-1_deliverability_2026-12-17.pdf"' },
      }),
    )
    URL.createObjectURL = vi.fn(() => 'blob:report')
    URL.revokeObjectURL = vi.fn()
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})

    await user.click(screen.getByRole('button', { name: 'Download report (PDF)' }))

    await vi.waitFor(() => expect(click).toHaveBeenCalledTimes(1))
    const link = click.mock.contexts[0] as HTMLAnchorElement
    expect(link.download).toBe('SYN-1_deliverability_2026-12-17.pdf')
    expect(fetchMock.mock.calls[1][0]).toBe('/api/reports')
  })

  it('draws both charts once results arrive', async () => {
    mockFetch(200, completed)
    await runExample()
    await screen.findByText('Summary')
    expect(screen.getByText('Deliverability', { selector: '.charts__title' })).toBeInTheDocument()
    expect(screen.getByText(/slope 1\/n = 1\.285/)).toBeInTheDocument()
  })
})
