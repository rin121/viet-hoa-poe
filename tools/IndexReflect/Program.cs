using System.Reflection;
var asm = Assembly.LoadFrom(@"..\LibGGPK3\win-x64\LibGGPK3.dll");
foreach (var t in asm.GetTypes().Where(t => t.Name == "Index"))
{
    Console.WriteLine("TYPE " + t.FullName);
    foreach (var m in t.GetMembers(BindingFlags.Public | BindingFlags.Instance))
        Console.WriteLine(m.MemberType + " " + m.Name);
}
