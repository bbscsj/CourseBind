# 讀懂缺測值 / Missing observations

## 一筆空白的雨量紀錄 / A blank reading
週一的雨量欄填了 0 毫米，週二的欄位是空白。你會怎麼讀這兩筆紀錄？ / Monday’s entry shows 0 mm of rain. Tuesday’s entry is blank. How would you describe each day?
> 先讓學員閱讀 weather.csv，請他們分別描述兩天的紀錄。 / Open weather.csv and ask learners to describe each entry.

## 零值代表什麼？ / What does zero mean?
週一的雨量計正常運作，測得 0 毫米。這筆資料可以用來計算平均雨量。 / The gauge was working on Monday and recorded 0 mm. We can include this reading in an average.
> 詢問學員需要哪些資訊才能信任這個零值。 / Ask how learners would verify that the gauge worked.

## 週二的空白 / Tuesday’s blank
週二的雨量計故障。即使當天下過雨，儀器也沒有留下讀數。 / The gauge failed on Tuesday. Even if it rained, the instrument recorded no measurement.
> 問學員能否從儀器故障推斷當天的天氣。 / Ask what the failure tells us about the weather.

## 平均值的分母 / The denominator
兩天只有一筆有效讀數。若把總雨量除以二，就等於假設週二的雨量也是零。 / Only one of the two days has a valid reading. Dividing the recorded total by two would treat Tuesday’s missing value as zero.
> 請學員說明有效觀察日數與日曆天數的差別。 / Ask learners to distinguish observed days from calendar days.

## 報告缺測 / Reporting missing data
報告可以寫「週一測得 0 毫米。週二儀器故障，雨量未知。」 / A report could say, “The gauge recorded 0 mm on Monday. Equipment failure left Tuesday’s rainfall unknown.”
> 請學員為下一次缺測擬一則簡短的註記。 / Ask learners to write a note for the next missing observation.
