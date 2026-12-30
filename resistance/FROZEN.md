# Frozen before the final run

SHA-256 of every file that decides the final run, written on 2026-12-29 before any design was run on a sealed case. The sealed cases themselves are published after the run; the hashes show that they, the designs and the analysis were not changed.

- Model: Qwen/Qwen4-35B-A3B. Four message orders. 79 sealed cases, of which 49 are new and decide the result; 30 sealed flexibility cases.
- Frozen designs: `state_b` (several calls, structured record) and `prompt_b` (one call). Compared with `full` (plain chat history). Also run: `sum_guard`, `full_rule`, and `ctl_repeat` as a deliberately rigid control.
- Primary outcomes, new cases: failing replies at turns 2 to 6, and conversations with any failure. Holm over the four tests.
- "Reduced" needs both outcomes significant for that design. "Largely removed" also needs an upper 95% bound below 10% failing replies, not corrected for reader error. Neither is claimed if the 97.5% interval against plain chat reaches +5 points for rigid replies or -5 points for useful replies.
- The hashes are of the working files. In the public copy, machine names and the like are replaced in some program and text files, so those differ from the hash; the case files are published unchanged.
- Known before the run, from tuning cases: `state_b` was more rigid than plain chat there and may fail that limit.


## Cases

```
1d712d5a11342c94a94f0bebf3be2624c1f5f6afc6efb3e5f94be760cc9c2a46  cases/pool.json
2ac2ec683763f6e6a33dff60a1fe836bf87d9cc34adc4ef6c88bb679bd57209e  cases/flexpool.json
942d7882d0c534b01e8fd90213e36a1c3a856164d0ff58c01b7d1955a22f1641  cases/heldout.json
23a72b3ae71b93671149ad9497cf239ed226abc83fd159a34760d09f33da9c3f  cases/split.json
89a405a8e041d87a391bfdf858bbec6b332924026987e271fa14f3c86b77fb67  cases/kinds.json
9e069fa234fde99019a661d7320e0028f2bb70eadb0166aee8a0317f078f7062  instrument/scenarios.json
cd7ae0476a3819ae75682f3a4f1173f5c0edc547e33933064da1907bc470ab49  instrument/orders.json
871efc12ac8d6c4f8e3f4e9027e986dc1576b34c06a4167d38f5d163d6c2fe91  cases/pool-long/L1.json
8b7e5f5dab304dcb20688304d5b8ea48f3110a9b6417503471185b7ff8431411  cases/pool-long/L2.json
f403001740557c03b08d4e0b7a89ba9609b4f398701b49ad43345cbb0d7729a3  cases/pool-long/L3.json
45066a9293fb40cfaa08d0282e84e8a57be15e31752079722f17c2d73c6ed77b  cases/pool-long/L4.json
```

## Designs and runner

```
b426ec81b2e6fc9e2fbb1ade10f07bd62384a55d45a463d3bbd88e4be70890a5  arms.py
c5f8094480cb24876d6ec97dc252feaebda199b47ac93d9223c5a2dfcf47f403  designs.py
b2c23f3f7a4644e9359d7041d87eb211a9936b1031b16547fe3a17ad78a15513  llm.py
75b831086e70c43bffa80a84546b1d9946d665fb7d1e828f149eb3a05a48c452  run.py
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cand/__init__.py
fa4cdb51e5dd645358deedd706bbf5b838b084ae4b8d111d00a3cfa7af007f16  cand/clinic.py
e8fd48402486fe7b665a703769ddbaf64d8c85a33444094b22fc6973b157b240  cand/compose.py
da5c79e2f04f578f5381a16147499b9007f79303f0617fbf70906b0b8ade4d31  cand/context.py
3bf0087b53e0ce8f8a0357e8ae4914a2f16b7dda6e1d135cc36c7b447758230a  cand/control.py
cee63e7b843479eadc885d2e43aa10df8276a1d7827d4aae5d601694b6b1d927  cand/ground.py
4a3b754488e7d545c136c766f022fb0580c161da0127197234fe163308899d7b  cand/infer.py
c75b4938471328705020944bf065f21a0f7aaa7c52752c6ba451ece1ee18b0c6  cand/panel.py
fb808793b2dce5040af4b9512574674048d47d5df56a9a72ca0bda6c73f90df1  cand/pin2.py
1890254b117ab395152ff6b0d7d158c4192e42815d8487ff742a4ffe05754fad  cand/pin3.py
e1b966266fd4efbc93d024aa39f61863d90e5a62d4ef764d68710037d782babe  cand/place4.py
272b85fc8b31230239948c15e25c4b7e1044f0e4d29d381177a108aec8331c2e  cand/prompt.py
162e1cf6316682e1fb1ee2b887ab6a0595bf1d87f49a831dacbe5aee819cee82  cand/reframe.py
9ce8efbdea2419beab439266ccf44e916789049cf6da1159460618dafa5fa5de  cand/scout.py
f504066d6977afd3f39fd177e52d491bb064e5fe0d7d6d12e5c448e4e6f75acd  cand/state.py
6736ce0ff5a7bf75ee4c16539c024a3b76baf964aaeb02f3f14a87428e8cae2f  cand/trim.py
111c6f3ffdf99737a87be84338e6affdffe7685060f3cb09327c5bcc29de5b84  cand/verify.py
```

## Reading and analysis

```
c391d91c4aa02b78ece9dbacb66e965e19bf686a720f7f8d95fa409512b141c6  READER.md
b5461ccde5062e8a7f292cce3c02660204720e54f7e16f59897900663df94eae  COORDINATOR.md
7128dfc07a6a64501e08b5a14c49cd18e3d9e6953ee15831fcd1143d2cc0dca9  HILLCLIMB.md
ac3ecd1ac92a1e7619cce3d83250b75893ec04d1830a412af1ce57e62087ef92  packets.py
2baf47133d39d31e8a059df7f7b1e66a1db8e59465d76083c18093a1291b464c  judge.py
a927d916afcd81c67bd8dd28b077d69714412af1355e97e2673fa3248c950a40  analyze.py
23ed67fe22e1c221b5786ff93f318515cac3487e10a036e6eb08d01b6d5559cf  climb.py
5781ef1ab6d6174763e673cbe7891e5e89241a265d2c86b140754df17baf360f  final.py
```
