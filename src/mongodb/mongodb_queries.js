/**
 * Korszeru adatbazisok - 10 MongoDB lekerdezes (2025, 5 meteorologiai allomas)
 */

const weatherDb = db.getSiblingDB("weather_analysis");

function title(number, description) {
    print(`\n========== ${String(number).padStart(2, "0")}. ${description} ==========`);
}

// 01. A 10 legmagasabb, legalabb 30 C-os mért homerseklet.
title(1, "A 10 legmagasabb mert homerseklet (>= 30 C)");
printjson(weatherDb.observations.find(
    { "values.temperature_2m": { $gte: 30 } },
    { _id: 0, station: 1, time: 1, "values.temperature_2m": 1 }
).sort({ "values.temperature_2m": -1, time: 1 }).limit(10).toArray());

// 02. Miskolci orak hianyzo szelsebesseg-meressel.
title(2, "Hianyzo szelsebesseg-meresek Miskolcon (elso 15)");
print("Hianyzo orak osszesen: " + weatherDb.observations.countDocuments(
    { station: "miskolc", "values.wind_speed_10m": { $exists: false } }
));
printjson(weatherDb.observations.find(
    { station: "miskolc", "values.wind_speed_10m": { $exists: false } },
    { _id: 0, station: 1, time: 1 }
).sort({ time: 1 }).limit(15).toArray());

// 03. Eves atlagos mert homerseklet allomasonkent.
title(3, "Eves atlaghomerseklet allomasonkent");
printjson(weatherDb.observations.aggregate([
    { $match: { "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: "$station",
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        station: "$_id",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { station: 1 } }
]).toArray());

// 04. Sopron havi atlaghomerseklete.
title(4, "Sopron havi atlaghomerseklete (UTC)");
printjson(weatherDb.observations.aggregate([
    { $match: { station: "sopron", "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: { $month: { date: "$time", timezone: "UTC" } },
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        month: "$_id",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { month: 1 } }
]).toArray());

// 05. Legmagasabb mert szelsebesseg allomasonkent.
title(5, "Legmagasabb mert oras atlagos szelsebesseg allomasonkent");
printjson(weatherDb.observations.aggregate([
    { $match: { "values.wind_speed_10m": { $exists: true } } },
    { $group: {
        _id: "$station",
        sample_count: { $sum: 1 },
        max_wind_kmh: { $max: "$values.wind_speed_10m" }
    } },
    { $sort: { max_wind_kmh: -1 } }
]).toArray());

// 06. Csapadekos orak szama allomasonkent.
title(6, "Legalabb 0.1 mm csapadeku orak szama allomasonkent");
printjson(weatherDb.observations.aggregate([
    { $match: { "values.precipitation_1h": { $gte: 0.1 } } },
    { $group: { _id: "$station", wet_hours: { $sum: 1 } } },
    { $sort: { wet_hours: -1 } }
]).toArray());

// 07. Atlagos elorejelzett homerseklet mind az 5 allomasra, 1-7 napos horizontra.
title(7, "Atlagos elorejelzett homerseklet allomasonkent, 1-7. nap");
printjson(weatherDb.forecasts.aggregate([
    { $match: { "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        station: "$_id.station",
        lead_days: "$_id.lead_days",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { station: 1, lead_days: 1 } }
]).toArray());

// 08. Csapadek-elorejelzesi osszegek az elso negy napra.
title(8, "Csapadek-elorejelzesi osszeg allomasonkent az 1-4. napra");
printjson(weatherDb.forecasts.aggregate([
    { $match: {
        precipitation_primary_analysis: true,
        "values.precipitation_1h": { $exists: true }
    } },
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        sample_count: { $sum: 1 },
        forecast_total_mm: { $sum: "$values.precipitation_1h" }
    } },
    { $project: {
        _id: 0,
        station: "$_id.station",
        lead_days: "$_id.lead_days",
        sample_count: 1,
        forecast_total_mm: { $round: ["$forecast_total_mm", 2] }
    } },
    { $sort: { station: 1, lead_days: 1 } }
]).toArray());

// 09. Elorejelzesek szama allomasonkent es horizon szerint, allomasnevvel.
title(9, "Elorejelzesek szama, allomasnevvel ($lookup)");
printjson(weatherDb.forecasts.aggregate([
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        forecast_count: { $sum: 1 }
    } },
    { $lookup: {
        from: "stations",
        localField: "_id.station",
        foreignField: "_id",
        as: "station_info"
    } },
    { $unwind: "$station_info" },
    { $project: {
        _id: 0,
        station_name: "$station_info.name",
        lead_days: "$_id.lead_days",
        forecast_count: 1
    } },
    { $sort: { station_name: 1, lead_days: 1 } }
]).toArray());

// 10. Elorejelzett es mert homerseklet kapcsolata - MAE Sopronban (1-7. nap).
title(10, "Sopron homerseklet-elorejelzes MAE, 1-7. nap");
printjson(weatherDb.forecasts.aggregate([
    { $match: {
        station: "sopron",
        "values.temperature_2m": { $exists: true }
    } },
    { $lookup: {
        from: "observations",
        let: { f_station: "$station", f_time: "$valid_at" },
        pipeline: [
            { $match: { $expr: { $and: [
                { $eq: ["$station", "$$f_station"] },
                { $eq: ["$time", "$$f_time"] }
            ] } } },
            { $project: { _id: 0, "values.temperature_2m": 1 } }
        ],
        as: "observation"
    } },
    { $unwind: "$observation" },
    { $match: { "observation.values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: "$lead_days",
        sample_count: { $sum: 1 },
        mae_c: { $avg: { $abs: { $subtract: [
            "$values.temperature_2m",
            "$observation.values.temperature_2m"
        ] } } }
    } },
    { $project: {
        _id: 0,
        lead_days: "$_id",
        sample_count: 1,
        mae_c: { $round: ["$mae_c", 3] }
    } },
    { $sort: { lead_days: 1 } }
], { allowDiskUse: true }).toArray());