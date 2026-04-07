
Tool to automatically convert web specialised .vtt files to .ass files which are more compatible with locally run video players

.vtt files generally fail to display all text when there are multiple dialogues at a time on media players, 
meanwhile a basic .ass conversion will allow multiple dialogues but often have all text overlap upon one another.
You can fix this using subtitle edit, but I find it inconvenient to do so each time I get a show, so I made a tool which can do it right in my shows folder.

The python file is responsible for formatting the text overlaps correctly, the bat file is for everything else.

## Requirements

- Python3 on PATH
- Subtitle Edit (if not installed to "C:\Program Files\Subtitle Edit\SubtitleEdit.exe", you will need to edit the path in the .bat file)

## Usage

Paste the .bat file and python file together, either into a singular show folder or into the parent directory of all your shows

Run the .bat file

Folders in the current directory or next subdirectory with .vtt files will be detected, and properly formatted .bat file versions will be made of them

.vtt files will be preserved in a ".vtt originals" folder in each show directory

On subsequent uses, you will be prompted if you would like to run the .ass conversion to the .vtt files within ".vtt originals" again
