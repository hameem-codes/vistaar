import { expect, test } from '@playwright/test'

test.describe('Vistaar Live Browser QA (processed_data_refreshed)', () => {
  test('Overview, Extraction, Findings, Review Workbench, and Reports load without errors', async ({ page }) => {
    const consoleErrors: string[] = []
    const pageErrors: string[] = []
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text())
    })
    page.on('pageerror', (err) => pageErrors.push(err.message))

    await page.goto('/')
    await expect(page.locator('body')).toBeVisible()
    await page.screenshot({ path: 'test-results/01-overview.png', fullPage: true })

    for (const [label, shot] of [
      ['Extraction', 'test-results/02-extraction.png'],
      ['Findings', 'test-results/03-findings.png'],
      ['Review Workbench', 'test-results/04-review-workbench.png'],
      ['Reports', 'test-results/05-reports.png'],
    ] as const) {
      await page.getByRole('button', { name: label }).first().click()
      await page.waitForTimeout(500)
      await expect(page.locator('body')).toBeVisible()
      await page.screenshot({ path: shot, fullPage: true })
    }

    expect(pageErrors).toEqual([])
    expect(consoleErrors).toEqual([])
  })
})
