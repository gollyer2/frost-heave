"""Makes the sound files.

python render.py                      everything
python render.py catch perfect_a      some: names, or the beginning of names
python render.py feet hands           whole chapters: feet hands ball crowd special valley menu music
python render.py --jobs 4 ...         how many processes (default 4)
"""
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
import book

CHAPTERS = ('feet', 'hands', 'ball', 'crowd', 'special', 'valley', 'menu', 'music')


def job(name):
    book.load()
    return book.make(name)


def pick(words):
    names = book.load()
    out = []
    for w in words:
        if w in CHAPTERS:
            out += [n for n in names if book.recipe(n)['fn'].__module__ == w]
        else:
            out += [n for n in names if n == w or w in book.files_of(n)] or [n for n in names if n.startswith(w)]
    return list(dict.fromkeys(out)) if words else names


if __name__ == '__main__':
    a = sys.argv[1:]
    jobs = 4
    if '--jobs' in a:
        i = a.index('--jobs')
        jobs = min(5, int(a[i + 1]))
        del a[i:i + 2]
    todo = pick(a)
    if not todo:
        sys.exit('nothing by that name')
    if len(todo) == 1 or jobs < 2:
        for n in todo:
            print(book.make(n), flush=True)
    else:
        with Pool(min(jobs, len(todo))) as pool:
            for said in pool.imap_unordered(job, todo):
                print(said, flush=True)
