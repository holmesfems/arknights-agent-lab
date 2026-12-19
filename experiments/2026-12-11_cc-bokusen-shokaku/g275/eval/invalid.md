# 通常モードで成立しなかった入力列

実戦の失敗を表さない。記録済み入力の初エラー、または未完了時の予測侵入を示す。

## development

|予測|試行|記録末秒|通常|初エラーまたは予測侵入|
|---|---|---|---|---|
|A|seven23|157.09|INVALID|107.29秒 enemy on stone tile|
|A|D02|168.07|DEFEAT|{'t': 140.7, 'id': 19, 'name': '浪裏玄跳', 'hp': 55629.5, 'pos': [4, -1]}|
|A|A04|154.44|INVALID|94.34秒 insufficient SP|
|AR|seven23|157.09|INVALID|107.29秒 enemy on stone tile|
|AR|D02|168.07|DEFEAT|{'t': 140.7, 'id': 19, 'name': '浪裏玄跳', 'hp': 55314.7, 'pos': [4, -1]}|
|AR|A04|154.44|INVALID|94.34秒 insufficient SP|
|B|water8|155.05|INVALID|50.26秒 stone unavailable|
|B|seven23|157.09|INVALID|50.85秒 stone unavailable|
|B|D02|168.07|INVALID|50.73秒 stone unavailable|
|B|E05|117.8|INVALID|50.64秒 stone unavailable|
|B|A04|154.44|INVALID|50.78秒 stone unavailable|
|C|water8|155.05|INVALID|122.33秒 no free clone|
|C|seven23|157.09|INVALID|138.36秒 insufficient DP|
|C|D02|168.07|INVALID|119.66秒 missing 彷徨の檻@6,3|
|C|A04|154.44|INVALID|94.34秒 insufficient SP|

## validation

|予測|試行|記録末秒|通常|初エラーまたは予測侵入|
|---|---|---|---|---|
|A|A01|99.7|INVALID|94.46秒 insufficient SP|
|A|A03|105.91|INVALID|94.46秒 insufficient SP|
|A|A05|152.3|INVALID|94.38秒 insufficient SP|
|A|D03|141.32|INVALID|107.29秒 enemy on stone tile|
|B|A01|99.7|INVALID|50.77秒 stone unavailable|
|B|A02|88.64|INVALID|50.83秒 stone unavailable|
|B|A03|105.91|INVALID|50.74秒 stone unavailable|
|B|A05|152.3|INVALID|50.78秒 stone unavailable|
|B|D01|105.91|INVALID|50.74秒 stone unavailable|
|B|D03|141.32|INVALID|50.68秒 stone unavailable|
|B|E02|100.31|INVALID|50.81秒 stone unavailable|
|B|E03|94.25|INVALID|50.7秒 stone unavailable|
|B|E04|105.9|INVALID|50.75秒 stone unavailable|
|B|E06|109.64|INVALID|50.78秒 stone unavailable|
|C|A01|99.7|INVALID|94.46秒 insufficient SP|
|C|A03|105.91|INVALID|94.46秒 insufficient SP|
|C|A05|152.3|INVALID|94.38秒 insufficient SP|

## holdout

|予測|試行|記録末秒|通常|初エラーまたは予測侵入|
|---|---|---|---|---|
|A|C01|138.36|INVALID|94.34秒 insufficient SP|
|A|F01|130.26|INVALID|94.41秒 insufficient SP|
|A|G01|157.42|INVALID|107.29秒 enemy on stone tile|
|B|B01|87.14|INVALID|50.76秒 stone unavailable|
|B|C01|138.36|INVALID|50.57秒 stone unavailable|
|B|F01|130.26|INVALID|50.73秒 stone unavailable|
|B|G01|157.42|INVALID|50.76秒 stone unavailable|
|C|C01|138.36|INVALID|94.34秒 insufficient SP|
|C|F01|130.26|INVALID|94.41秒 insufficient SP|
|C|G01|157.42|INVALID|141.32秒 insufficient DP|

## secondary

|予測|試行|記録末秒|通常|初エラーまたは予測侵入|
|---|---|---|---|---|
|A|silver_16dfb5f7a2343674_1797075632530794000|117.8|INVALID|67.51秒 absent|
|A|silver_1bce1c389308c047_1797074983442846400|83.09|INVALID|67.62秒 absent|
|A|silver_246d58e2b97a4e67_1797075849410136700|117.88|INVALID|67.51秒 absent|
|A|silver_356bca2091140c35_1797076123216345600|138.47|INVALID|67.62秒 absent|
|A|silver_9e2cf2d135fc702e_1797076362515865300|102.0|INVALID|67.62秒 absent|
|A|silver_df03c929ec09d455_1797075370141081400|117.88|INVALID|67.51秒 absent|
|B|silver_16dfb5f7a2343674_1797075632530794000|117.8|INVALID|50.21秒 stone unavailable|
|B|silver_1bce1c389308c047_1797074983442846400|83.09|INVALID|50.21秒 stone unavailable|
|B|silver_246d58e2b97a4e67_1797075849410136700|117.88|INVALID|50.21秒 stone unavailable|
|B|silver_356bca2091140c35_1797076123216345600|138.47|INVALID|50.21秒 stone unavailable|
|B|silver_9e2cf2d135fc702e_1797076362515865300|102.0|INVALID|50.21秒 stone unavailable|
|B|back_a523289628840fa4_1797068537895262700|154.31|INVALID|50.25秒 stone unavailable|
|B|silver_df03c929ec09d455_1797075370141081400|117.88|INVALID|50.21秒 stone unavailable|
|C|silver_356bca2091140c35_1797076123216345600|138.47|INVALID|120.55秒 no free clone|
|C|back_a523289628840fa4_1797068537895262700|154.31|INVALID|119.66秒 missing 彷徨の檻@5,3|

## ice

|予測|試行|記録末秒|通常|初エラーまたは予測侵入|
|---|---|---|---|---|
|A|ice_5a3001fef0601f3d_1797071334214453300|135.08|INVALID|134.53秒 insufficient DP|
|A|ice_800116b13eac1d1b_1797070667441343300|156.58|INVALID|120.53秒 no free clone|
|A|ice_bb9fbe54a9f96ae0_1797070359599964100|153.2|INVALID|120.54秒 no free clone|
|A|ice_f8c0b3f2e79ea9c6_1797069262217322500|117.92|INVALID|116.12秒 no free clone|
|B|ice_5a3001fef0601f3d_1797071334214453300|135.08|INVALID|50.24秒 stone unavailable|
|B|ice_6aabd9f967819758_1797067261166928800|143.18|INVALID|50.25秒 stone unavailable|
|B|ice_800116b13eac1d1b_1797070667441343300|156.58|INVALID|50.25秒 stone unavailable|
|B|ice_9cde063ea2726906_1797069722810259900|155.59|INVALID|50.24秒 stone unavailable|
|B|ice_bb9fbe54a9f96ae0_1797070359599964100|153.2|INVALID|50.24秒 stone unavailable|
|B|ice_c8bc5730ac5690e2_1797068863987163600|138.42|INVALID|50.25秒 stone unavailable|
|B|ice_e6bf1de6841b8584_1797067620098712400|138.36|INVALID|50.25秒 stone unavailable|
|B|ice_f8c0b3f2e79ea9c6_1797069262217322500|117.92|INVALID|50.24秒 stone unavailable|
|C|ice_5a3001fef0601f3d_1797071334214453300|135.08|INVALID|119.55秒 missing 彷徨の檻@6,3|
|C|ice_6aabd9f967819758_1797067261166928800|143.18|INVALID|119.66秒 missing 彷徨の檻@6,3|
|C|ice_800116b13eac1d1b_1797070667441343300|156.58|INVALID|120.53秒 no free clone|
|C|ice_9cde063ea2726906_1797069722810259900|155.59|DEFEAT|{'t': 147.3, 'id': 19, 'name': '浪裏玄跳', 'hp': 61093.9, 'pos': [4, -1]}|
|C|ice_bb9fbe54a9f96ae0_1797070359599964100|153.2|INVALID|120.54秒 no free clone|
|C|ice_e6bf1de6841b8584_1797067620098712400|138.36|INVALID|119.66秒 missing 彷徨の檻@6,3|
|C|ice_f8c0b3f2e79ea9c6_1797069262217322500|117.92|INVALID|116.12秒 no free clone|
