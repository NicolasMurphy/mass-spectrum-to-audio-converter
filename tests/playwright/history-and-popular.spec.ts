import { test, expect } from "./fixtures";
import { waitForGenerate } from "./test-helpers";

test.describe("History and Popular Compounds", () => {
  test("clicking a compound in Most Generated list populates the search field", async ({
    page,
    compoundInput,
  }) => {
    // wait for /popular API, then grab the first compound badge
    const firstBadge = page.getByTestId("popular-compound").first();
    await expect(firstBadge).toBeVisible();
    const compoundName = await firstBadge.textContent();

    await firstBadge.click();

    await expect(compoundInput).toHaveValue(compoundName?.trim() ?? "");
  });

  test("a Most Generated badge can be focused and activated with the keyboard", async ({
    page,
    compoundInput,
  }) => {
    const firstBadge = page.getByTestId("popular-compound").first();
    await expect(firstBadge).toBeVisible();
    const compoundName = await firstBadge.textContent();

    await firstBadge.focus();
    await expect(firstBadge).toBeFocused();
    await firstBadge.press("Space");

    await expect(compoundInput).toHaveValue(compoundName?.trim() ?? "");
    await expect(firstBadge).toBeFocused();
  });

  test("clicking a Most Generated badge leaves Enter free to generate", async ({
    page,
  }) => {
    const firstBadge = page.getByTestId("popular-compound").first();
    await expect(firstBadge).toBeVisible();

    await firstBadge.click();
    await expect(firstBadge).not.toBeFocused();

    await waitForGenerate(page, () => page.keyboard.press("Enter"));
  });

  test("after generating audio, the compound appears in Recently Generated", async ({
    page,
    compoundInput,
    generateButton,
  }) => {
    await compoundInput.fill("caffeine");
    await expect(compoundInput).toHaveValue("caffeine");
    await waitForGenerate(page, () => generateButton.click());
    await expect(page.getByText("Success!")).toBeVisible();

    const recentlyGeneratedList = page.getByTestId("recently-generated-list");
    await expect(recentlyGeneratedList.getByText(/caffeine/i)).toBeVisible();
  });

  test("clicking a compound in Recently Generated populates the search field and switches to massbank mode", async ({
    page,
    compoundInput,
    generateButton,
  }) => {
    // generate audio for caffeine to populate recently generated
    await compoundInput.fill("caffeine");
    await expect(compoundInput).toHaveValue("caffeine");
    await waitForGenerate(page, () => generateButton.click());
    await expect(page.getByText("Success!")).toBeVisible();

    // switch to custom mode so we can verify it switches back
    await page.getByRole("button", { name: "Custom" }).click();
    const spectrumTextarea = page.getByRole("textbox", { name: "Spectrum Data" });
    await expect(spectrumTextarea).toBeVisible();

    const recentlyGeneratedList = page.getByTestId("recently-generated-list");
    await recentlyGeneratedList
      .getByRole("button", { name: /^caffeine$/i })
      .first()
      .click();

    // input should be populated and we should be back in massbank mode
    await expect(compoundInput).toHaveValue(/caffeine/i);
    await expect(spectrumTextarea).not.toBeVisible();
    await expect(compoundInput).toBeVisible();
  });

  test("most generated compounds are displayed on page load", async ({
    page,
  }) => {
    // Wait for at least one badge to appear — the /popular API call is async
    // and .count() doesn't retry, so we must wait for visibility first.
    const popularCompounds = page.getByTestId("popular-compound");
    await expect(popularCompounds.first()).toBeVisible();

    const count = await popularCompounds.count();
    expect(count).toBeGreaterThan(0);
  });

  test("recently generated section is present on page load", async ({
    page,
  }) => {
    await expect(
      page.getByRole("heading", { name: "Recently Generated" })
    ).toBeVisible();
    await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
    await expect(
      page
        .getByTestId("recently-generated-list")
        .or(page.getByText("No compounds generated yet.").last())
    ).toBeVisible();
  });

  test("both lists show a loading skeleton until their request resolves", async ({
    page,
  }) => {
    let release!: () => void;
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route(/\/(history|popular)\?limit=/, async (route) => {
      await held;
      await route.continue();
    });
    await page.reload();

    await expect(page.locator('[aria-busy="true"]')).toHaveCount(2);
    await expect(page.getByTestId("popular-compound")).toHaveCount(0);

    release();
    await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
    await expect(page.getByTestId("popular-compound").first()).toBeVisible();
  });

  test("both lists say so when nothing has been generated", async ({
    page,
  }) => {
    await page.route(/\/history\?limit=/, (route) =>
      route.fulfill({ json: { history: [] } })
    );
    await page.route(/\/popular\?limit=/, (route) =>
      route.fulfill({ json: { popular: [] } })
    );
    await page.reload();

    await expect(page.getByText("No compounds generated yet.")).toHaveCount(2);
    await expect(page.getByTestId("recently-generated-list")).toHaveCount(0);
  });
});
