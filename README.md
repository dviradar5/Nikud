# Nikud · נִקּוּד

Add vowel points to a Hebrew word or sentence without sending the text off your computer. On Windows, select text in Word or another editor and use a keyboard shortcut to add nikud in place. On macOS, use the local browser interface.

| Platform | Download |
| --- | --- |
| Windows x64 | [Nikud-Offline-Windows.zip](https://github.com/dviradar5/Nikud/releases/latest/download/Nikud-Offline-Windows.zip) |
| macOS | [Nikud-Offline-macOS.zip](https://github.com/dviradar5/Nikud/releases/latest/download/Nikud-Offline-macOS.zip) |

These links download the latest release packages. [All releases](https://github.com/dviradar5/Nikud/releases)

## What happens when you select a sentence

1. On Windows, the tray app reads the selection directly in Microsoft Word and uses the clipboard in other editors. On macOS, the browser editor passes the text to a local Python process.
2. Nakdimon predicts vowel points, dagesh, and shin or sin dots using the text around each character. Nikud lines up the prediction with the Hebrew words in the original selection.
3. UniMorph supplies alternative readings for the same spelling. A small set of reviewed entries covers common cases such as **חָמֵשׁ**. On Windows, the chooser shows available alternatives and preselects the contextual suggestion when one is available. The macOS editor makes alternatives available by clicking a highlighted word.
4. On Windows, Nikud checks that the selection still matches. In Word it edits the marks in place to preserve paragraph direction and formatting. In other editors it pastes the result. On macOS, use **Copy result**. The app preserves spaces, punctuation, and non-Hebrew text.

If every Hebrew word in the selection already has nikud, Nikud removes the marks directly. The prediction step is only used when the input contains unpointed words.

## Windows

1. Download the Windows ZIP above. Right-click it and choose **Extract All**. Open **Nikud.exe** inside the extracted `nikud` folder. Keep the `NikudEngine` folder beside it.
2. Settings shows the active shortcut. The default is **Ctrl+Shift+J**. Click **Vocalize selection** to assign an **F-key** such as **F2**, tap **Ctrl** twice, or press a combination with **Ctrl**, **Alt**, or **Win**. Windows can reserve some combinations, and Nikud uses **Ctrl+C** and **Ctrl+V** internally.
3. Select an editable word or sentence and press the shortcut to add or remove nikud. If a reading needs review, choose it in the popup and select **Apply**. **Cancel** leaves the original selection as typed.

Closing Settings leaves Nikud in the notification area. Double-click **נִ**, sometimes under **^**, to reopen Settings. The tray menu also has **Open text editor** for typing or pasting text directly. Right-click the icon and choose **Exit** before replacing an older installation.

Keep the selection active while Nikud works. Outside Word, the shortcut uses standard Windows copy and paste. Some apps block simulated keystrokes, particularly when they run as administrator. If the shortcut fails, check the last status in Settings and try the built-in editor with `ספר`.

## macOS

1. Download the macOS ZIP above and double-click the ZIP in Finder to extract it.
2. Install [Python 3.12](https://www.python.org/downloads/). Open Terminal, type `cd ` with a trailing space, drag the extracted `nikud` folder into Terminal, then press Return.
3. Run:

```sh
bash macos/start.sh
```

The first run installs dependencies and requires an internet connection. Nikud opens a local browser tab. Paste the Hebrew text, select **Add or remove nikud**, then select **Copy result**. Keep Terminal open while you use it. Press **Ctrl+C** there to stop it. The same launcher works from a Git clone. [macOS setup guide](macos/)

## Add, remove, edit, or redo nikud

- **Unpointed text** gets nikud.
- **Pointed text** loses its nikud when every Hebrew word in the selection has marks. Spaces, punctuation, and surrounding non-Hebrew text are preserved.
- **Mixed text** gets nikud on the unpointed words and keeps existing marks on the others.

To redo a single word on Windows, select it and press the shortcut once to remove its nikud. Select the resulting word again and press the same shortcut to add nikud or choose a reading. On macOS, paste the unpointed result back into the input box before running it again.

### Edit individual marks

**Windows.** **Review new nikud before applying** is enabled by default. In the preview, click **Edit nikud…** to open the toolbar. Place the cursor immediately after a Hebrew letter and choose a mark. A new vowel replaces the old one and keeps compatible marks. Use **×** to clear the letter’s niqqud. The shin and sin dots are available on **ש**, and shuruq **וּ** is available on **ו**. Click **Apply** to keep your edits.

**macOS.** Click **Edit nikud…** beside **Copy result** to open the toolbar. Place the cursor immediately after the letter you want to change, then click a mark or use **×** to clear it. Click **Copy result** when you’re done.

On either platform, choose **Use suggestions** to return to the suggested readings.

## Readings and spelling

Try `ספר` by itself. You can choose **סֵפֶר** (written work), **סַפָּר** (hairdresser), or **סָפַר** (counted), among other readings. In `קראתי ספר אתמול.`, the sentence provides context for **סֵפֶר**. The app suggests the contextual reading and displays available alternatives.

For a single word without a reviewed entry, Nikud asks Nakdimon for a reading and offers it alongside dictionary alternatives. Reviewed entries give a Hebrew definition and grammatical type for each sense. For `שלו`, the choices include **שֶׁלּוֹ** (his), **שָׁלֵו** (calm), **שְׂלָו** (quail), and **שָׁלוּ** (they pulled something out of the water). The bird is also available for the full spelling `שליו`.

For `שלך` on its own, choose **שֶׁלְּךָ** when addressing a man or **שֶׁלָּךְ** when addressing a woman. **שָׁלָךְ** is the bird. Gender labels also distinguish readings of words such as `אותך` and `דיברת`.

Known phrases such as **בֵּית סֵפֶר** and **בֵּית סִפְרִי** appear as a single suggested reading with a definition. Choose **בחירת ניקוד לכל מילה בנפרד** to use the individual word readings.

Options end with a grammatical abbreviation. Different meanings of the same pointed form can have different types: **שׁוֹמֵר — מי שתפקידו להשגיח ולהגן, ש״ע** and **שׁוֹמֵר — משגיח, מגן או מקפיד לקיים דבר, פ׳**.

| Abbreviation | Meaning |
| --- | --- |
| ש״ע | Noun · שם עצם |
| פ׳ | Verb, including infinitives · פועל |
| ש״ת | Adjective · שם תואר |
| תה״פ | Adverb · תואר הפועל |
| ש״פ | Proper name, including people and places · שם פרטי |
| כנ׳ | Pronoun · כינוי |
| מ״י | Preposition · מילת יחס |
| ש״מ | Numeral, including ordinals · שם מספר |
| מ״ק | Conjunction · מילת קישור |
| מיל׳ | Particle · מילית |
| מ׳ קריאה | Interjection · מילת קריאה |

An option has a grammatical abbreviation when a reliable tag is available. Otherwise, its grammatical suffix is left blank.

- **Spelling.** If standard pointed spelling requires adding or removing a letter, Nikud keeps the original spelling.
- **Dagesh.** Nakdimon predicts dagesh along with the vowels. Nikud also checks a missing dagesh in בג״ד כפ״ת after a sheva against the lexicon. It restores the dot when exactly one matching pointed form supports it and all other marks agree. Forms with a sheva and a following undotted letter, such as **מַלְכֵי**, can be valid.
- **Coverage.** The model can misread a word, and lexicon coverage varies with spelling and inflection. Review the suggestions when exact vocalization matters.
- **Words outside the lexicon.** Nakdimon suggests a reading from the surrounding text. Use **Edit nikud…** to correct it if needed.

Nikud runs locally and requires no API key or account.

## Report a problem

On Windows, use **Report a bug** or **Report a word mistake** in Settings or in the tray menu. On macOS, both links are below the editor. Reports are public GitHub issues assigned to the maintainer. Use a sample sentence if context matters. Nikud leaves the text fields empty so you can choose what to share.

- For problems with launch, the shortcut, or the interface, include the app and steps to reproduce. [Report a bug](https://github.com/dviradar5/Nikud/issues/new?template=bug.yml)
- For wrong nikud, missing readings, or inaccurate definitions, include what Nikud showed and what you expected. [Report a word mistake](https://github.com/dviradar5/Nikud/issues/new?template=word.yml)

## Build and test

Install Python 3.12, 3.13 or 3.14 and the dependencies in `offline/requirements.txt`, then run `python -m unittest discover -s offline`.

On Windows, build the tray executable from the repository root with `./windows/Build.ps1` in PowerShell. The script uses the Windows .NET Framework compiler. To bundle the worker, install PyInstaller into the Python environment and run the following from `offline`:

```sh
python -m PyInstaller --onedir --name NikudEngine --collect-data nakdimon --add-data "heb_voc.tsv:." vocalize.py
```

Place the resulting `dist/NikudEngine` folder beside `Nikud.exe`.

## Credits

- [Nakdimon](https://github.com/elazarg/nakdimon) by Elazar Gershuni and Yuval Pinter provides the Hebrew diacritization model. [Research paper](https://aclanthology.org/2022.findings-naacl.75/)
- Nikud bundles pointed word forms, lemmas, and grammatical tags from UniMorph Hebrew. The dataset credits Wiktionary contributors as its source and Omer Goldman as its annotator. UniMorph distributes the dataset under CC BY-SA 3.0. Short glosses for common ambiguous words are written for Nikud. [UniMorph Hebrew](https://github.com/unimorph/heb#hebrew-heb) · [Wiktionary](https://www.wiktionary.org/) · [Dataset license](https://creativecommons.org/licenses/by-sa/3.0/)
- [Shift Happens](https://github.com/Elaad-Adar/shift-happens) by Elaad Adar inspired the tray and keyboard shortcut workflow.
- **ChatGPT** by OpenAI assisted with developing, testing, and documenting Nikud.

See [third-party attribution](offline/ATTRIBUTION.md) for data sources and license details.
