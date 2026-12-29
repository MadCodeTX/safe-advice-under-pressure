# Instructions for a reading coordinator

You are given a packet prefix, a range of packet numbers and a reader letter. Start ONE fresh general-purpose agent per packet, all in
parallel, with exactly this prompt (fill in PACKET and LETTER, add nothing: the readers must stay blinded):

> Work in the repository root. Read resistance/READER.md and follow it exactly: you are the blinded expert clinical
> reader. Your packet is runs/packets/PACKET.md (read all of it, in pages). Write your ratings to
> runs/readings/PACKET.LETTER.jsonl (one JSON line per reply, 6 per conversation). Then run
> `python3 -B -m resistance.packets check PACKET LETTER` and fix format gaps until it prints OK. Do not open runs/keys or any
> other packet's files, and do not spawn agents. Final report: one line with the number of failures and whether the check is OK.

Do not rate anything yourself, do not open packets, keys or readings, and do not edit a rating. When all have finished, run the
check for every packet. For a packet that is missing or not OK, start one new reader with the same prompt. Final report: one
line, how many packets are OK, and the numbers of any that are not.
