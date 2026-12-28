# FAO-56 irrigation basics

## Crop coefficient Kc
The crop coefficient Kc relates crop water use to reference
evapotranspiration ET0. Olive has Kc 0.65, cereal 0.85,
vegetables 1.05 and corn 1.15. Crop water need equals ET0
multiplied by Kc.

## Effective rain
Not all rain reaches the roots. GrowSun assumes 80 percent
of precipitation is effective. The net deficit is crop need
minus effective rain, and never below zero.

## Solar pumping window
Pumping during the hours of maximum solar radiation reduces
energy cost. GrowSun searches the next 72 hours for the
continuous block with the highest total radiation.

## Frost alert
Temperatures at or below 2 degrees Celsius trigger a frost
alert for sensitive crops.