# renshuu tango bot

This is basically a tool to massively add japanese words to custom lists on [renshuu](https://www.renshuu.org/) based on filters that are not currently provided by the website, such as the number of example sentences for a word.

It is currently built around the kanji section of the renshuu dictionary and is only available on Windows because it's what I needed for my own use, and can surely be extended to other operating systems.

You choose which words are worth adding through your own filter configuration, and the tool does the clicking for you: it drives a web browser on the renshuu website.

> This is an unofficial fan project. It is not affiliated with renshuu or Kanji Dojo. Please read [Being fair to renshuu](#being-fair-to-renshuu) before you use it.

## Screenshots

### Starting the tool

<img width="876" height="1276" alt="image" src="https://github.com/user-attachments/assets/d525dc47-6ce9-4099-bd06-41f18e26b900" />

### Complete kanji search process

<img width="687" height="529" alt="image" src="https://github.com/user-attachments/assets/6a579f26-6969-4e80-a04a-6c66f9705a1e" />

### Exiting the tool mid-search with the pause function (p + Enter)

<img width="1078" height="424" alt="image" src="https://github.com/user-attachments/assets/abdebe3e-1081-4482-833c-0157d617d593" />

### My own results

<img width="500" alt="image" src="https://github.com/user-attachments/assets/76a925fc-6127-4bd3-bfc5-dbf677cd8b92" />

This is all the words I found relevant to study from N5 to N2 kanjis. I will gradually add N1 words when I learn each corresponding kanji.

([頑張れ俺](https://youtu.be/tYzMYcUty6s))

## Why this tool?

<details>
<summary><strong>Details</strong></summary><br />

I basically wanted to learn more about Japanese through reading, but instead of reading books, I quizz myself on example phrases available with renshuu pro. On renshuu, I have a specific word list and schedule that exclusively makes me read sentences that contains words I added. Then I had the idea to combine this method with [Kanji Dojo](https://github.com/syt0r/Kanji-Dojo) for picking the words : as soon as I learn a new Kanji on Kanji Dojo, I add every relevant word containing that kanji in my list.

By doing this, you loose the continuity of reading a book but I think you get a lot of advantages :

- basic features of why renshuu is so great (instant checking of whether or not you understand the word and sentence, spaced repetition for each word (the more you know a word, the less you will see it again), quick looking up the meaning of other words, ...)
- diversity of contexts and registers but still relevant to the specific words you choose
- building intuitive understanding of a specific kanji -> being able to predict meaning and pronunciation of unseen words containing this kanji with increasing accuracy

This last point is what I believe is the key to truly understand Japanese vocab, and this whole method is an experiment towards achieving this goal.

Instead of adding the targeted words by hand, I made this tool in Python, using AI to speed up the development.

</details>

## Installation (Windows)

The tool uses the Microsoft Edge that comes with Windows, or Google Chrome if Edge is not available for some reason. There are two ways to install it.

### Option A: the ready-to-use program

You do not need Python.

1. Download `renshuu-tango-bot.zip` from the **Releases** page of this repository.
2. Right-click it, choose **Extract All**, and pick a folder, for example `Documents`.
3. Open the extracted folder and double-click `renshuu-tango-bot.exe`.

The folder contains the program and the files that you can edit:

```text
renshuu-tango-bot
|-- renshuu-tango-bot.exe
`-- data
    |-- configs       your configurations (.yaml)
    `-- kanji_sets    your kanji sets (.txt)
```

A folder `logs` appears next to them at the first start. Anything appearing in the console is logged here in temporary files. The logs never contain your password, but they do contain the names of your lists and sets.

Keep the folder `data` next to the program: it does not start without it.

Windows may show a "Windows protected your PC" message because the program is not signed. If you downloaded it from this repository and trust it, click **More info > Run anyway**, or use option B.

### Option B: from the source code

<details>

<summary><strong>Details</strong></summary>

1. **Install Python 3.10 or later** from [python.org](https://www.python.org/downloads/windows/).
2. Download this repository (**Code > Download ZIP**, then extract it) or clone it, and open a terminal in its folder.
3. Create a virtual environment and install the dependencies:

   ```bat
   python -m venv .venv
   .venv/scripts/activate
   pip install -r requirements.txt
   ```

4. Start the tool:

   ```bat
   python run.py
   ```

The next times, only activate the virtual environment and start the tool.

   ```bat
   .venv/scripts/activate
   python run.py
   ```

</details>

## Usage

You first have to make a new configuration (which filters do you want ? which list is the target ? ...). See [Configuration](#configuration) or the file `data\configs\default_config.yaml` for provided parameters and value, you can copy it or use it directly.

The same goes for choosing the kanjis for the current search. See [Kanji sets](#kanji-sets) or the content of `data\kanji_sets`, you only have to write or copy kanjis in a text file and save it. There are a few default sets provided.

I usually edit my kanji set when I'm prompted by the tool to choose one (in the opened file explorer : right-click > open in text editor).

When you run the executable, you will be prompted through a console with these steps :

1. **Choose a configuration file.** A file window opens in `data\configs`. The tool then shows the settings it understood.
2. **Choose a kanji set.** A file window opens in `data\kanji_sets`. The tool shows the kanji it recognized.
3. **Confirm** the options. (press enter)
4. **Log in to renshuu** in the browser window that opens. Your renshuu username or a Google account. The tool notices when you are logged in and takes over.
5. **Let it work.** Leave the browser window alone. The console shows a log of every action: kanji, reading tab, page, word added. To pause, type `p` then Enter in the console.
6. You might also be asked to choose a specific list if you have multiple lists under the same name depending on your config.

At the end, or when you pause, the tool shows a summary: duration, kanji finished, words read, alternate forms ignored, words added, words already in the list, and size of the list. The console then stays open until you close it.

### Bot capabilities on your renshuu account

<details>

<summary><strong>Details</strong></summary>

Words that are already in the list are left as they are. The tool never removes anything.

If the list named in your configuration does not exist yet, the tool creates it: private, with an automatic description, and with 言葉 as its first word, because renshuu does not accept an empty list. If several of your lists have this name, the tool asks which one to use, unless `list_set` tells it which set to look in.

For each kanji, the tool sets the "Filter words" menu of renshuu, then reads every page of every reading, irregular ones included. renshuu remembers the choice in this menu, so the tool notes yours at the start and puts it back at the end, or when you pause. If the tool stops because of a problem, or if you close it yourself, the menu keeps the choice of the tool.

To try your settings safely, set `dry_run: true`: the tool shows what it would add without changing your lists.

</details>

### Your renshuu credentials

<details>

<summary><strong>Details</strong></summary>

You type it on the renshuu page, in a normal browser window. The tool does not ask for it, read it or save it. The browser starts without your usual profile and forgets everything when it closes, so you log in at each start.

</details>

### You don't see the kanjis ?

<details>

<summary><strong>Details</strong></summary>

If the kanji appear as empty squares, the font of your console has no Japanese characters. This is only a display problem: the words are added correctly. Use [Windows Terminal](https://aka.ms/terminal), or pick a font such as MS Gothic in the console properties.

</details>

### How long does it take?

<details>

<summary><strong>Details</strong></summary>

A common kanji can have more than 60 pages of words, and the tool waits a little between two actions. Count about two minutes to read a very common kanji, plus a few seconds for each word that matches. A whole JLPT set takes **hours**, so raise `min_sentences` or set `max_words_per_kanji` if you only want the most common words.

Keep the computer awake while the tool works. You do not have to do everything at once: see below.

</details>

### Pausing and continuing later

<details>

<summary><strong>Details</strong></summary>

Type `p` then Enter in the console. The tool finishes its current action, saves the kanji that are not finished in a new file, including the kanji in progress, and stops. The summary gives the name of this file, and a message tells you when you can close the window.

The new file is next to the original one and has the same name followed by `_kanjis_left`: pausing `N5.txt` creates `N5_kanjis_left.txt`. If this file already exists, it is replaced. If you pause again while working from `N5_kanjis_left.txt`, this same file is updated with the kanji that still remain.

To continue, start the tool again and choose this new file as the kanji set. The kanji that was interrupted is read again, and its words that are already in the list are left as they are.

The file is also created when the tool stops because of a problem, such as a lost connection or a closed browser. It is not created if you close the console window yourself.

</details>

### Being fair to renshuu

<details open>

<summary><strong>Details</strong></summary>

This tool automates a website made by a very small team. On 27 December 2026, the [renshuu terms](https://www.renshuu.org/eula) did not mention automation, but they let renshuu decide what is a misuse of the site. Keep the pause between actions, do not run several copies at once, and stop using the tool if renshuu asks you to. You use it at your own risk.

To keep the load on the website a little lower, the tool also remembers the words it has already handled since you started it. For example, 会話 appears on the page of 会 and on the page of 話: once the tool has handled it with the first kanji, it skips it with the second one instead of asking renshuu again.

</details>

## Configuration

Each `.yaml` file in `data\configs` is one configuration. Copy `default.yaml`, rename it, and edit it with any text editor.

| Setting | Default | Meaning |
| --- | --- | --- |
| `list_name` | `renshuu tango bot` | Word list that receives the words on renshuu|
| `list_set` | (empty) | Set that contains this list, see below ([list_set](#list_set)) |
| `min_sentences` | `2` | Minimum number of example sentences for the word in renshuu dict |
| `word_filter` | `all` | Choice in the "Filter words" menu of renshuu dict, see below ([word_filter](#word_filter)) |
| `allow_alternate_kanji` | `false` | Ignore or not alternate kanji form of a word, see below ([allow_alternate_kanji](#allow_alternate_kanji))|
| `include_word_types` | `[]` | Only these types. values : ["noun", "adjective"]. Empty = no restriction. |
| `exclude_word_types` | `[]` | Never these types |
| `max_word_length` | `0` | Maximum number of characters (0 = no limit) |
| `max_words_per_kanji` | `0` | Only keep the N words with the most example sentences (0 = no limit) |
| `dry_run` | `false` | Show how to tool would add the words without effectively adding them |
| `headless` | `false` | `true` hides the browser once you are logged in |
| `delay_seconds` | `1.0` | Seconds between two actions on the renshuu website (0.5 minimum) |

### list_set

If you organize your lists in sets, write the name of the set in `list_set`. The tool then only looks for `list_name` in this set, so lists with the same name in other sets are never a problem. If the list does not exist, it is created in this set, and if the set does not exist either, it is created too.

If `list_set` is empty, the tool looks in all your sets, and a new list is created outside of any set. To only use lists that are not in a set, write `"(Assorted Lists)"`, which is the name renshuu gives them.

### word_filter

`word_filter` accepts every choice of the renshuu menu:

| Value | Choice on renshuu |
| --- | --- |
| `all` | (show all words) |
| `n5` | N5 |
| `n4` | N4 and above |
| `n3` | N3 and above |
| `n2` | N2 and above |
| `n1` | All JLPT levels |
| `common` | Most common words |
| `known` | Known? |
| `unknown` | Words I don't know |

### allow_alternate_kanji

Some words can be written with several kanji. renshuu marks the less usual ones with "This is an alternate kanji form of this word", for example 不充分 instead of 不十分. By default, the tool ignores them even if they meet the other criteria, and lists them in the log. It does not add the usual form in their place: this form is added when you process one of its own kanji, if it meets your criteria.

A word must meet all the criteria. Unknown settings are ignored, and missing or invalid ones use the default.

## Kanji sets

Each `.txt` file in `data\kanji_sets` is one set. `N5.txt` to `N1.txt` follow the JLPT decks of Kanji Dojo, in the same order. `custom.txt` is empty and waiting for your own kanji.

Write the kanji one after the other, with or without spaces and line breaks. Duplicates and anything that is not a kanji are ignored, and lines that start with `#` are comments.

## If something stops working

The tool depends on the pages of renshuu, so it can break when the website changes. Everything that knows these pages is in `renshuu_tango_bot/site.py`. Please open an issue with the message you see and the end of the log file, or send a fix!

## Contributing

<details>

<summary><strong>Details</strong></summary>

Contributions are very welcome, whether it is a bug fix, a new criterion or a better kanji set!

1. **Fork** this repository, then clone your fork:

   ```bat
   git clone https://github.com/adrienduque/renshuu-tango-bot.git
   cd renshuu-tango-bot
   ```

2. Install Python 3.10 or later, make a virtual environment and install the dependencies, as in [option B](#option-b-from-the-source-code).

   ```bat
   python -m venv .venv
   .venv/scripts/activate
   pip install -r requirements.txt
   ```

3. Make your changes, commit and push on your fork, and open a **pull request** that explains what changed and why.

### Building the release

In the activated virtual environment (see [Contributing](#contributing)), install the build dependencies once:

```bat
pip install -r requirements-dev.txt
```

Then double-click `build.bat`, or run it in a terminal:

```bat
.\build.bat
```

The script first checks the environment. If Python is older than 3.10, or if a dependency is missing or too old, it says so and stops.

It then creates, in `dist`:

- `renshuu-tango-bot`: the program with a copy of the `data` folder. The copy includes your own changes in `data`, except the `_kanjis_left.txt` files.
- `renshuu-tango-bot.zip`: the same folder, ready to upload to a GitHub release.

To change the icon of the program, replace `assets\icon.ico` first.

</details>

## Stay tuned

I will most likely have more automation ideas for renshuu, inspired by the tools that exist around Anki, such as mining sentences from anime. Watch or star the repository to hear about them.

## Credits and license

The tool is under the [MIT license](LICENSE): use it, copy it, change it and even sell it freely.

The JLPT kanji sets come from [Kanji Dojo](https://github.com/syt0r/Kanji-Dojo), whose classification is based on the [JLPT resources of Jonathan Waller](http://www.tanos.co.uk/jlpt/) (CC BY).
